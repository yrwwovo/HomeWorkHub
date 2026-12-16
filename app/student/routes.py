"""学生端：查看作业、提交、撤回、历史版本。"""
import hashlib

from flask import abort, current_app, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user

from ..services import operations
from ..extensions import db
from ..guards import student_required
from ..models import (
    ASSIGNMENT_CLOSED,
    ASSIGNMENT_PUBLISHED,
    SUBMISSION_DELETED,
    SUBMISSION_SUBMITTED,
    Assignment,
    CourseClass,
    Submission,
    SubmissionFile,
)
from ..services import audit, naming, storage
from ..utils import fmt_local, utcnow
from . import student_bp


def _student_or_403():
    student = current_user.student
    if student is None:
        abort(403)
    return student


def _visible_assignments(student):
    class_ids = student.class_ids()
    if not class_ids:
        return []
    return (
        Assignment.query.join(CourseClass, Assignment.class_id == CourseClass.id)
        .filter(
            Assignment.class_id.in_(class_ids),
            Assignment.status.in_([ASSIGNMENT_PUBLISHED, ASSIGNMENT_CLOSED]),
            CourseClass.is_archived.is_(False),
        )
        .order_by(Assignment.deadline.is_(None), Assignment.deadline, Assignment.created_at.desc())
        .all()
    )


def _effective(assignment_id: int, student_id: int) -> Submission | None:
    return (
        Submission.query.filter_by(
            assignment_id=assignment_id,
            student_id=student_id,
            status=SUBMISSION_SUBMITTED,
        )
        .order_by(Submission.version.desc())
        .first()
    )


def _history(assignment_id: int, student_id: int) -> list[Submission]:
    return (
        Submission.query.filter_by(assignment_id=assignment_id, student_id=student_id)
        .order_by(Submission.version.desc())
        .all()
    )


@student_bp.route("/")
@student_required
def dashboard():
    student = _student_or_403()
    assignments = _visible_assignments(student)
    rows = []
    for assignment in assignments:
        submission = _effective(assignment.id, student.id)
        rows.append(
            {
                "assignment": assignment,
                "submission": submission,
                "open": assignment.accepts_submission(),
                "overdue": assignment.deadline is not None and utcnow() > assignment.deadline,
            }
        )
    pending = [r for r in rows if r["submission"] is None and r["open"]]
    return render_template(
        "student/dashboard.html",
        student=student,
        rows=rows,
        pending=pending,
        class_count=len({a.class_id for a in assignments}),
    )


def _assignment_for_student(assignment_id: int):
    student = _student_or_403()
    assignment = db.session.get(Assignment, assignment_id)
    if assignment is None or assignment.status == "draft":
        abort(404)
    if assignment.class_id not in student.class_ids():
        abort(404)
    if assignment.course_class.is_archived:
        abort(404)
    return student, assignment


@student_bp.route("/assignments/<int:assignment_id>")
@student_required
def assignment_detail(assignment_id: int):
    student, assignment = _assignment_for_student(assignment_id)
    submission = _effective(assignment.id, student.id)
    history = _history(assignment.id, student.id)
    preview = None
    if assignment.max_files > 1 and "{index}" in assignment.naming_template:
        context = naming.build_context(
            assignment.course_class, student, assignment, (submission.version + 1) if submission else 1, 1
        )
        try:
            preview = naming.build_stored_name(
                assignment.naming_template, context, assignment.ext_list[0]
            )
        except naming.NamingError:
            preview = None
    return render_template(
        "student/assignment_detail.html",
        student=student,
        assignment=assignment,
        submission=submission,
        history=history,
        preview=preview,
    )


@student_bp.route("/submissions/<int:submission_id>/receipt")
@student_required
def receipt(submission_id: int):
    """可打印回执 / JSON，与详情页、manifest 同源。"""
    student = _student_or_403()
    submission = db.session.get(Submission, submission_id)
    if submission is None or submission.student_id != student.id:
        abort(404)
    assignment = submission.assignment
    files = [
        {
            "original_name": f.original_name,
            "stored_name": f.stored_name,
            "size_bytes": f.size_bytes,
            "sha256": f.sha256,
        }
        for f in submission.files
    ]
    payload = {
        "receipt_no": f"SUB-{submission.id:06d}",
        "assignment": assignment.title,
        "course": assignment.course_class.name,
        "student_no": student.student_no,
        "name": student.name,
        "version": submission.version,
        "submitted_at": fmt_local(submission.submitted_at, "%Y-%m-%d %H:%M:%S"),
        "late": submission.submitted_at > assignment.deadline if assignment.deadline else False,
        "files": files,
    }
    if request.args.get("format") == "json":
        return jsonify(payload)
    return render_template(
        "student/receipt.html",
        submission=submission,
        assignment=assignment,
        student=student,
        files=files,
        payload=payload,
    )


def _file_size(upload) -> int:
    upload.stream.seek(0, 2)
    size = upload.stream.tell()
    upload.stream.seek(0)
    return size


@student_bp.route("/assignments/<int:assignment_id>/submit", methods=["POST"])
@student_required
@operations.serialized
def submit(assignment_id: int):
    student, assignment = _assignment_for_student(assignment_id)
    if not assignment.is_published:
        flash("该作业当前不接受提交。", "warning")
        return redirect(url_for("student.assignment_detail", assignment_id=assignment.id))
    if not assignment.accepts_submission():
        if assignment.status != "published":
            flash("该作业已关闭，不再接受提交。", "danger")
        else:
            flash("作业已截止，且不允许迟交。", "danger")
        return redirect(url_for("student.assignment_detail", assignment_id=assignment.id))

    uploads = [f for f in request.files.getlist("files") if f and f.filename]
    if not uploads:
        flash("请至少选择一个文件。", "danger")
        return redirect(url_for("student.assignment_detail", assignment_id=assignment.id))
    if len(uploads) > assignment.max_files:
        flash(f"最多只能提交 {assignment.max_files} 个文件。", "danger")
        return redirect(url_for("student.assignment_detail", assignment_id=assignment.id))

    note = (request.form.get("note") or "").strip()
    if len(note) > 255:
        flash("备注不能超过 255 个字符。", "danger")
        return redirect(url_for("student.assignment_detail", assignment_id=assignment.id))

    allowed = assignment.ext_list
    limit_bytes = assignment.max_size_mb * 1024 * 1024
    prepared = []
    for upload in uploads:
        _, ext = naming.split_extension(upload.filename)
        if ext not in allowed:
            flash(f"「{upload.filename}」格式不允许（允许：{assignment.allowed_exts}）。", "danger")
            return redirect(url_for("student.assignment_detail", assignment_id=assignment.id))
        if _file_size(upload) > limit_bytes:
            flash(f"「{upload.filename}」超过单文件上限 {assignment.max_size_mb} MB。", "danger")
            return redirect(url_for("student.assignment_detail", assignment_id=assignment.id))
        prepared.append((upload, ext))

    warning = operations.check_upload(assignment.class_id, sum(_file_size(u) for u, _ in prepared))
    if warning:
        flash(warning, "danger")
        return redirect(url_for("student.assignment_detail", assignment_id=assignment.id))
    previous = (
        Submission.query.filter_by(assignment_id=assignment.id, student_id=student.id)
        .order_by(Submission.version.desc())
        .first()
    )
    version = (previous.version + 1) if previous else 1
    dest_dir = f"{assignment.course_class.code}/{assignment.folder_name}"
    saved_paths: list[str] = []
    files_meta = []
    try:
        for index, (upload, ext) in enumerate(prepared, start=1):
            context = naming.build_context(
                assignment.course_class, student, assignment, version, index
            )
            stored_name = naming.build_stored_name(assignment.naming_template, context, ext)
            result = storage.save_upload(upload, dest_dir, stored_name)
            saved_paths.append(result["relative_path"])
            files_meta.append(
                {
                    "original_name": upload.filename[:255],
                    "stored_name": result["stored_name"],
                    "relative_path": result["relative_path"],
                    "ext": ext,
                    "size_bytes": result["size_bytes"],
                    "sha256": result["sha256"],
                }
            )
    except (storage.StorageError, naming.NamingError, OSError) as exc:
        for relative in saved_paths:
            try:
                storage.absolute_path(relative).unlink(missing_ok=True)
            except (storage.StorageError, OSError):
                pass
        flash(f"提交失败：{exc}", "danger")
        return redirect(url_for("student.assignment_detail", assignment_id=assignment.id))

    try:
        combined = hashlib.sha256()
        for meta in files_meta:
            combined.update(bytes.fromhex(meta["sha256"]))

        submission = Submission(
            assignment_id=assignment.id,
            student_id=student.id,
            version=version,
            status=SUBMISSION_SUBMITTED,
            submitted_at=utcnow(),
            is_late=assignment.is_late_submission(),
            note=note or None,
            content_hash=combined.hexdigest(),
            file_count=len(files_meta),
        )
        db.session.add(submission)
        db.session.flush()
        for meta in files_meta:
            db.session.add(SubmissionFile(submission_id=submission.id, **meta))
        audit.log_action(
            "SUBMISSION_CREATE",
            target_type="submission",
            target_id=submission.id,
            detail={
                "assignment_id": assignment.id,
                "version": version,
                "files": [m["stored_name"] for m in files_meta],
                "late": submission.is_late,
            },
        )
        db.session.commit()

    except Exception:
        db.session.rollback()
        for relative in saved_paths:
            storage.absolute_path(relative).unlink(missing_ok=True)
        raise

    flash(
        f"提交成功，回执编号 #{submission.id}（v{version}），"
        f"时间 {fmt_local(submission.submitted_at, '%Y-%m-%d %H:%M:%S')}。"
        "请到作业详情页核对文件名与 SHA-256。",
        "success",
    )
    return redirect(url_for("student.assignment_detail", assignment_id=assignment.id))


@student_bp.route("/submissions/<int:submission_id>/files/<int:file_id>")
@student_required
def download_file(submission_id: int, file_id: int):
    """学生下载自己提交的文件，用于核对落盘内容。"""
    from flask import send_file

    student = _student_or_403()
    submission = db.session.get(Submission, submission_id)
    if submission is None or submission.student_id != student.id:
        abort(404)
    file = db.session.get(SubmissionFile, file_id)
    if file is None or file.submission_id != submission.id:
        abort(404)
    path = storage.absolute_path(file.relative_path)
    if not path.exists():
        abort(404)
    return send_file(path, as_attachment=True, download_name=file.stored_name)


@student_bp.route("/submissions/<int:submission_id>/files/<int:file_id>/preview")
@student_required
def preview_file(submission_id: int, file_id: int):
    """在浏览器内直接看，不必先下载——核对"交上去的是不是这份"。"""
    student = _student_or_403()
    submission = db.session.get(Submission, submission_id)
    if submission is None or submission.student_id != student.id:
        abort(404)
    file = db.session.get(SubmissionFile, file_id)
    if file is None or file.submission_id != submission.id:
        abort(404)
    mimetype = storage.preview_mime(file.ext)
    if mimetype is None:
        abort(415)
    path = storage.absolute_path(file.relative_path)
    if not path.exists():
        abort(404)
    audit.log_action(
        "FILE_PREVIEW",
        target_type="submission",
        target_id=submission.id,
        detail={"file": file.stored_name, "student_no": student.student_no},
    )
    db.session.commit()
    return storage.inline_response(path, mimetype, file.stored_name)


@student_bp.route("/submissions/<int:submission_id>/withdraw", methods=["POST"])
@student_required
@operations.serialized
def withdraw(submission_id: int):
    student = _student_or_403()
    submission = db.session.get(Submission, submission_id)
    if submission is None or submission.student_id != student.id:
        abort(404)
    if submission.status != SUBMISSION_SUBMITTED:
        flash("该提交已撤回。", "info")
        return redirect(url_for("student.assignment_detail", assignment_id=submission.assignment_id))
    assignment = submission.assignment
    if not assignment.is_open():
        flash("作业已截止，不能撤回。", "danger")
        return redirect(url_for("student.assignment_detail", assignment_id=assignment.id))

    moved = []
    try:
        for file in submission.files:
            dest = storage.move_to_trash(file.relative_path)
            if dest:
                moved.append((dest, file.relative_path))
        submission.status = SUBMISSION_DELETED
        submission.deleted_at = utcnow()
        audit.log_action(
            "SUBMISSION_WITHDRAW",
            target_type="submission",
            target_id=submission.id,
            detail={"assignment_id": assignment.id, "version": submission.version},
        )
        db.session.commit()
    except Exception:
        db.session.rollback()
        for dest, original in moved:
            (storage.trash_root() / dest).rename(storage.absolute_path(original))
        raise
    flash(f"已撤回 v{submission.version} 提交，可在截止前重新提交。", "warning")
    return redirect(url_for("student.assignment_detail", assignment_id=assignment.id))
