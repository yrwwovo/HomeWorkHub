"""教师端：班级、学生导入、作业、下载与导出。"""
import csv
import io
import uuid
from datetime import datetime, timedelta

from flask import (
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    send_file,
    url_for,
)
from flask_login import current_user
from sqlalchemy import func

from ..extensions import db
from ..guards import teacher_required
from ..models import (
    ASSIGNMENT_CLOSED,
    ASSIGNMENT_DRAFT,
    ASSIGNMENT_PUBLISHED,
    SUBMISSION_SUBMITTED,
    Assignment,
    CourseClass,
    DownloadLog,
    ImportBatch,
    Student,
    Submission,
    User,
)
from ..services import audit, exports, imports, naming, security, storage
from ..utils import fmt_local, parse_local_datetime, to_local, utcnow
from . import teacher_bp
from .helpers import (
    distinct_student_count,
    effective_submissions,
    open_assignments_for,
    owned_assignment_or_404,
    owned_class_or_404,
    progress_for,
    stats_for,
    students_of,
)

ALLOWED_EXTS = [
    "pdf",
    "docx",
    "doc",
    "xlsx",
    "xls",
    "pptx",
    "ppt",
    "zip",
    "rar",
    "7z",
    "png",
    "jpg",
    "jpeg",
    "txt",
    "md",
    "csv",
]


def _valid_code(code: str) -> bool:
    import re

    return bool(re.fullmatch(r"[A-Za-z0-9_-]{2,32}", code or ""))


@teacher_bp.route("/")
@teacher_required
def dashboard():
    classes = (
        CourseClass.query.filter_by(teacher_id=current_user.id)
        .order_by(CourseClass.is_archived, CourseClass.created_at.desc())
        .all()
    )
    assignments = (
        Assignment.query.join(CourseClass)
        .filter(CourseClass.teacher_id == current_user.id)
        .order_by(Assignment.created_at.desc())
        .limit(6)
        .all()
    )
    recent = (
        Submission.query.join(Assignment).join(CourseClass)
        .filter(
            CourseClass.teacher_id == current_user.id,
            Submission.status == SUBMISSION_SUBMITTED,
        )
        .order_by(Submission.submitted_at.desc())
        .limit(8)
        .all()
    )
    open_items = open_assignments_for(current_user.id)
    week_count = (
        Submission.query.join(Assignment).join(CourseClass)
        .filter(
            CourseClass.teacher_id == current_user.id,
            Submission.status == SUBMISSION_SUBMITTED,
            Submission.submitted_at >= utcnow() - timedelta(days=7),
        )
        .count()
    )
    return render_template(
        "teacher/dashboard.html",
        classes=classes,
        assignments=assignments,
        recent=recent,
        open_items=open_items[:5],
        stats={
            "classes": len(classes),
            "students": distinct_student_count(current_user.id),
            "open": len(open_items),
            "week": week_count,
        },
    )


@teacher_bp.route("/classes")
@teacher_required
def classes():
    items = (
        CourseClass.query.filter_by(teacher_id=current_user.id)
        .order_by(CourseClass.is_archived, CourseClass.created_at.desc())
        .all()
    )
    return render_template("teacher/classes.html", classes=items)


@teacher_bp.route("/classes/new", methods=["GET", "POST"])
@teacher_required
def class_new():
    values = {"name": "", "code": "", "description": ""}
    if request.method == "POST":
        values = {k: (request.form.get(k) or "").strip() for k in values}
        errors = []
        if not values["name"]:
            errors.append("班级名称不能为空")
        elif len(values["name"]) > 50:
            errors.append("班级名称不能超过 50 个字符")
        if not _valid_code(values["code"]):
            errors.append("班级代码需为 2–32 位字母、数字、下划线或短横线")
        elif CourseClass.query.filter(func.lower(CourseClass.code) == values["code"].lower()).first():
            errors.append("班级代码已被占用")
        if len(values["description"]) > 255:
            errors.append("班级说明不能超过 255 个字符")
        if errors:
            for message in errors:
                flash(message, "danger")
            return render_template("teacher/class_form.html", values=values, mode="new"), 400

        course_class = CourseClass(
            name=values["name"],
            code=values["code"],
            description=values["description"] or None,
            teacher_id=current_user.id,
        )
        db.session.add(course_class)
        db.session.flush()
        audit.log_action(
            "CLASS_CREATE",
            target_type="class",
            target_id=course_class.id,
            detail={"name": course_class.name, "code": course_class.code},
        )
        db.session.commit()
        flash(f"班级「{course_class.name}」已创建，下一步导入学生名单。", "success")
        return redirect(url_for("teacher.class_detail", class_id=course_class.id))

    return render_template("teacher/class_form.html", values=values, mode="new")


@teacher_bp.route("/classes/<int:class_id>")
@teacher_required
def class_detail(class_id: int):
    course_class = owned_class_or_404(class_id)
    students = students_of(course_class)
    assignments = (
        Assignment.query.filter_by(class_id=course_class.id)
        .order_by(Assignment.created_at.desc())
        .all()
    )
    assignment_rows = [
        {"assignment": a, "stats": progress_for(a, students)} for a in assignments
    ]
    recent_imports = (
        ImportBatch.query.filter_by(class_id=course_class.id)
        .order_by(ImportBatch.created_at.desc())
        .limit(5)
        .all()
    )
    return render_template(
        "teacher/class_detail.html",
        course_class=course_class,
        students=students,
        assignment_rows=assignment_rows,
        recent_imports=recent_imports,
    )


@teacher_bp.route("/classes/<int:class_id>/edit", methods=["GET", "POST"])
@teacher_required
def class_edit(class_id: int):
    course_class = owned_class_or_404(class_id)
    values = {
        "name": course_class.name,
        "code": course_class.code,
        "description": course_class.description or "",
    }
    if request.method == "POST":
        values = {k: (request.form.get(k) or "").strip() for k in values}
        archived = request.form.get("is_archived") == "on"
        errors = []
        if not values["name"]:
            errors.append("班级名称不能为空")
        elif len(values["name"]) > 50:
            errors.append("班级名称不能超过 50 个字符")
        if not _valid_code(values["code"]):
            errors.append("班级代码需为 2–32 位字母、数字、下划线或短横线")
        else:
            clash = CourseClass.query.filter(
                func.lower(CourseClass.code) == values["code"].lower(),
                CourseClass.id != course_class.id,
            ).first()
            if clash:
                errors.append("班级代码已被占用")
        if errors:
            for message in errors:
                flash(message, "danger")
            return render_template(
                "teacher/class_form.html", values=values, mode="edit", course_class=course_class
            ), 400

        course_class.name = values["name"]
        course_class.code = values["code"]
        course_class.description = values["description"] or None
        course_class.is_archived = archived
        audit.log_action(
            "CLASS_UPDATE",
            target_type="class",
            target_id=course_class.id,
            detail={"name": course_class.name, "archived": archived},
        )
        db.session.commit()
        flash("班级信息已保存。", "success")
        return redirect(url_for("teacher.class_detail", class_id=course_class.id))

    return render_template(
        "teacher/class_form.html", values=values, mode="edit", course_class=course_class
    )


@teacher_bp.route("/classes/<int:class_id>/students/import", methods=["GET", "POST"])
@teacher_required
def import_students(class_id: int):
    course_class = owned_class_or_404(class_id)
    if request.method == "POST":
        upload = request.files.get("file")
        if upload is None or not upload.filename:
            flash("请选择要导入的 .xlsx 或 .csv 文件。", "danger")
            return redirect(url_for("teacher.import_students", class_id=course_class.id))
        try:
            raw_rows = imports.parse_student_file(upload.stream, upload.filename)
            valid_rows, error_rows = imports.validate_rows(raw_rows)
            if not valid_rows:
                flash("没有可导入的有效行，请检查文件内容。", "danger")
                return render_template(
                    "teacher/import_upload.html",
                    course_class=course_class,
                    parsed=True,
                    valid_rows=[],
                    error_rows=error_rows,
                    filename=upload.filename,
                ), 400
            token = imports.save_pending(course_class.id, upload.filename, valid_rows, error_rows)
        except imports.ImportFileError as exc:
            flash(str(exc), "danger")
            return redirect(url_for("teacher.import_students", class_id=course_class.id))

        return redirect(
            url_for(
                "teacher.import_preview",
                class_id=course_class.id,
                token=token,
            )
        )

    return render_template("teacher/import_upload.html", course_class=course_class)


@teacher_bp.route("/classes/<int:class_id>/students/import/template.xlsx")
@teacher_required
def import_template(class_id: int):
    owned_class_or_404(class_id)
    stream = exports.import_template_workbook()
    return send_file(
        stream,
        as_attachment=True,
        download_name="学生名单导入模板.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


@teacher_bp.route("/classes/<int:class_id>/students/import/<token>", methods=["GET", "POST"])
@teacher_required
def import_preview(class_id: int, token: str):
    course_class = owned_class_or_404(class_id)
    try:
        payload = imports.load_pending(token, course_class.id)
    except imports.ImportFileError as exc:
        flash(str(exc), "danger")
        return redirect(url_for("teacher.import_students", class_id=course_class.id))

    if request.method == "POST":
        issue = not current_app.config["REQUIRE_ACTIVATION"] and request.form.get("issue_passwords") == "on"
        try:
            summary = imports.confirm_import(course_class, payload["valid"])
        except Exception:
            db.session.rollback()
            raise

        credentials = []
        if issue:
            for row in payload["valid"]:
                student = Student.query.filter_by(student_no=row["student_no"]).first()
                if student and not student.user.has_password():
                    temp = security.generate_temp_password()
                    student.user.set_password(temp)
                    student.user.must_change_password = True
                    student.user.auth_version += 1
                    credentials.append(
                        {"student_no": student.student_no, "name": student.name, "password": temp}
                    )

        batch = ImportBatch(
            class_id=course_class.id,
            teacher_id=current_user.id,
            filename=payload.get("filename"),
            total_rows=len(payload["valid"]) + len(payload["errors"]),
            valid_rows=len(payload["valid"]),
            invalid_rows=len(payload["errors"]),
            report_json=None,
        )
        db.session.add(batch)
        audit.log_action(
            "STUDENT_IMPORT",
            target_type="class",
            target_id=course_class.id,
            detail={"filename": payload.get("filename"), **summary, "issued": len(credentials)},
        )
        db.session.commit()
        imports.delete_pending(token)
        return render_template(
            "teacher/import_result.html",
            course_class=course_class,
            summary=summary,
            credentials=credentials,
            filename=payload.get("filename"),
        )

    return render_template(
        "teacher/import_preview.html",
        course_class=course_class,
        token=token,
        payload=payload,
    )


@teacher_bp.route(
    "/classes/<int:class_id>/students/<int:student_id>/reset-password", methods=["POST"]
)
@teacher_required
def reset_student_password(class_id: int, student_id: int):
    course_class = owned_class_or_404(class_id)
    student = db.session.get(Student, student_id)
    if student is None or course_class.id not in student.class_ids():
        abort(404)
    temp = security.generate_temp_password()
    student.user.set_password(temp)
    student.user.must_change_password = True
    student.user.auth_version += 1
    audit.log_action(
        "PASSWORD_RESET",
        target_type="student",
        target_id=student.id,
        detail={"student_no": student.student_no, "class_id": course_class.id},
    )
    db.session.commit()
    flash(
        f"已重置 {student.name}（{student.student_no}）的密码，临时密码：{temp}（仅显示一次，请立即转告）",
        "warning",
    )
    return redirect(url_for("teacher.class_detail", class_id=course_class.id))


@teacher_bp.route("/assignments")
@teacher_required
def assignments():
    status = request.args.get("status", "all")
    query = (
        Assignment.query.join(CourseClass)
        .filter(CourseClass.teacher_id == current_user.id)
    )
    if status in (ASSIGNMENT_DRAFT, ASSIGNMENT_PUBLISHED, ASSIGNMENT_CLOSED):
        query = query.filter(Assignment.status == status)
    items = query.order_by(Assignment.created_at.desc()).all()
    rows = [{"assignment": a, "stats": stats_for(a)} for a in items]
    counts = {
        "all": len(rows),
        "draft": sum(1 for r in rows if r["assignment"].status == ASSIGNMENT_DRAFT),
        "published": sum(1 for r in rows if r["assignment"].status == ASSIGNMENT_PUBLISHED),
        "closed": sum(1 for r in rows if r["assignment"].status == ASSIGNMENT_CLOSED),
    }
    return render_template("teacher/assignments.html", rows=rows, status=status, counts=counts)


def _assignment_defaults(course_class: CourseClass) -> dict:
    return {
        "title": "",
        "description": "",
        "deadline": "",
        "max_size_mb": 20,
        "max_files": 1,
        "naming_template": current_app.config["DEFAULT_NAMING_TEMPLATE"],
        "folder_name": "",
        "allow_late": False,
    }


def _read_assignment_form(course_class: CourseClass) -> tuple[dict, list, list]:
    values = {
        "title": (request.form.get("title") or "").strip(),
        "description": (request.form.get("description") or "").strip(),
        "deadline": (request.form.get("deadline") or "").strip(),
        "max_size_mb": request.form.get("max_size_mb") or "20",
        "max_files": request.form.get("max_files") or "1",
        "naming_template": (request.form.get("naming_template") or "").strip(),
        "folder_name": (request.form.get("folder_name") or "").strip(),
        "allow_late": request.form.get("allow_late") == "on",
    }
    selected_exts = request.form.getlist("allowed_exts")
    errors: list[str] = []

    if not values["title"]:
        errors.append("作业标题不能为空")
    elif len(values["title"]) > 100:
        errors.append("作业标题不能超过 100 个字符")
    if len(values["description"]) > 5000:
        errors.append("作业说明过长（最多 5000 字）")

    max_size_ceiling = int(current_app.config["MAX_SIZE_CEILING_MB"])
    max_files_ceiling = int(current_app.config["MAX_FILES_CEILING"])
    try:
        values["max_size_mb"] = int(values["max_size_mb"])
        if not 1 <= values["max_size_mb"] <= max_size_ceiling:
            errors.append(f"单文件大小需在 1–{max_size_ceiling} MB 之间")
    except ValueError:
        errors.append("单文件大小必须是整数")

    try:
        values["max_files"] = int(values["max_files"])
        if not 1 <= values["max_files"] <= max_files_ceiling:
            errors.append(f"文件数量需在 1–{max_files_ceiling} 个之间")
    except ValueError:
        errors.append("文件数量必须是整数")

    exts = [e.lower() for e in selected_exts if e.lower() in ALLOWED_EXTS]
    if not exts:
        errors.append("请至少勾选一种允许的扩展名")
    values["allowed_exts"] = exts

    if not values["folder_name"]:
        values["folder_name"] = naming.sanitize_component(values["title"])[:40]
    errors.extend(naming.validate_folder_name(values["folder_name"]))
    if not values["naming_template"]:
        values["naming_template"] = current_app.config["DEFAULT_NAMING_TEMPLATE"]
    errors.extend(naming.validate_template(values["naming_template"]))
    if values["max_files"] > 1 and "{index}" not in values["naming_template"]:
        errors.append("允许多文件时，命名模板必须包含 {index}，否则文件会重名")

    deadline = None
    if values["deadline"]:
        try:
            deadline = parse_local_datetime(values["deadline"])
        except ValueError as exc:
            errors.append(str(exc))
    values["deadline_dt"] = deadline

    return values, selected_exts, errors


def _preview_names(course_class: CourseClass, assignment: Assignment | None, values: dict):
    """给表单/详情页生成前 3 名学生的命名预览。"""
    samples = students_of(course_class)[:3]
    template = values.get("naming_template") or current_app.config["DEFAULT_NAMING_TEMPLATE"]
    ext = (values.get("allowed_exts") or ["pdf"])[0]
    previews = []
    for student in samples:
        context = naming.build_context(course_class, student, assignment, 1)
        try:
            previews.append(
                {"student": student, "name": naming.build_stored_name(template, context, ext), "error": None}
            )
        except naming.NamingError as exc:
            previews.append({"student": student, "name": None, "error": str(exc)})
    return previews


@teacher_bp.route("/classes/<int:class_id>/assignments/new", methods=["GET", "POST"])
@teacher_required
def assignment_new(class_id: int):
    course_class = owned_class_or_404(class_id)
    values = _assignment_defaults(course_class)
    selected_exts = ["pdf", "docx", "zip"]

    if request.method == "POST":
        values, selected_exts, errors = _read_assignment_form(course_class)
        if errors:
            for message in errors:
                flash(message, "danger")
            return render_template(
                "teacher/assignment_form.html",
                course_class=course_class,
                values=values,
                selected_exts=selected_exts,
                allowed_exts=ALLOWED_EXTS,
                mode="new",
                previews=_preview_names(course_class, None, values),
            ), 400

        publish = request.form.get("action") == "publish"
        assignment = Assignment(
            class_id=course_class.id,
            title=values["title"],
            description=values["description"],
            deadline=values["deadline_dt"],
            allow_late=values["allow_late"],
            allowed_exts=",".join(values["allowed_exts"]),
            max_size_mb=values["max_size_mb"],
            max_files=values["max_files"],
            naming_template=values["naming_template"],
            folder_name=values["folder_name"],
            status=ASSIGNMENT_PUBLISHED if publish else ASSIGNMENT_DRAFT,
            created_by=current_user.id,
        )
        db.session.add(assignment)
        db.session.flush()
        audit.log_action(
            "ASSIGNMENT_CREATE",
            target_type="assignment",
            target_id=assignment.id,
            detail={"title": assignment.title, "status": assignment.status},
        )
        db.session.commit()
        flash("作业已创建。" if not publish else "作业已创建并发布。", "success")
        return redirect(url_for("teacher.assignment_detail", assignment_id=assignment.id))

    return render_template(
        "teacher/assignment_form.html",
        course_class=course_class,
        values=values,
        selected_exts=selected_exts,
        allowed_exts=ALLOWED_EXTS,
        mode="new",
        previews=_preview_names(course_class, None, values),
    )


@teacher_bp.route("/assignments/<int:assignment_id>/edit", methods=["GET", "POST"])
@teacher_required
def assignment_edit(assignment_id: int):
    assignment = owned_assignment_or_404(assignment_id)
    course_class = assignment.course_class
    values = {
        "title": assignment.title,
        "description": assignment.description or "",
        "deadline": to_local(assignment.deadline).strftime("%Y-%m-%dT%H:%M")
        if assignment.deadline
        else "",
        "max_size_mb": assignment.max_size_mb,
        "max_files": assignment.max_files,
        "naming_template": assignment.naming_template,
        "folder_name": assignment.folder_name,
        "allow_late": assignment.allow_late,
        "allowed_exts": assignment.ext_list,
    }
    selected_exts = values["allowed_exts"]

    if request.method == "POST":
        values, selected_exts, errors = _read_assignment_form(course_class)
        if errors:
            for message in errors:
                flash(message, "danger")
            return render_template(
                "teacher/assignment_form.html",
                course_class=course_class,
                values=values,
                selected_exts=selected_exts,
                allowed_exts=ALLOWED_EXTS,
                mode="edit",
                assignment=assignment,
                previews=_preview_names(course_class, assignment, values),
            ), 400

        has_submissions = (
            Submission.query.filter_by(assignment_id=assignment.id).count() > 0
        )
        assignment.title = values["title"]
        assignment.description = values["description"]
        assignment.deadline = values["deadline_dt"]
        assignment.allow_late = values["allow_late"]
        assignment.allowed_exts = ",".join(values["allowed_exts"])
        assignment.max_size_mb = values["max_size_mb"]
        assignment.max_files = values["max_files"]
        assignment.naming_template = values["naming_template"]
        assignment.folder_name = values["folder_name"]
        audit.log_action(
            "ASSIGNMENT_UPDATE",
            target_type="assignment",
            target_id=assignment.id,
            detail={"title": assignment.title, "has_submissions": has_submissions},
        )
        db.session.commit()
        if has_submissions:
            flash("作业已更新。注意：命名规则/文件夹的修改只影响之后的提交，历史文件不会被改名。", "warning")
        else:
            flash("作业已更新。", "success")
        return redirect(url_for("teacher.assignment_detail", assignment_id=assignment.id))

    return render_template(
        "teacher/assignment_form.html",
        course_class=course_class,
        values=values,
        selected_exts=selected_exts,
        allowed_exts=ALLOWED_EXTS,
        mode="edit",
        assignment=assignment,
        previews=_preview_names(course_class, assignment, values),
    )


@teacher_bp.route("/assignments/<int:assignment_id>")
@teacher_required
def assignment_detail(assignment_id: int):
    assignment = owned_assignment_or_404(assignment_id)
    course_class = assignment.course_class
    students = students_of(course_class)
    latest = effective_submissions(assignment)
    submitted_ids = set(latest)
    missing = [s for s in students if s.id not in submitted_ids]
    stats = stats_for(assignment)
    logs = (
        DownloadLog.query.filter_by(assignment_id=assignment.id)
        .order_by(DownloadLog.created_at.desc())
        .limit(12)
        .all()
    )
    teacher_ids = {log.teacher_id for log in logs}
    teachers = (
        {u.id: u.display_name for u in User.query.filter(User.id.in_(teacher_ids)).all()}
        if teacher_ids
        else {}
    )
    last_batch = (
        db.session.query(func.max(DownloadLog.created_at))
        .filter(
            DownloadLog.assignment_id == assignment.id,
            DownloadLog.teacher_id == current_user.id,
            DownloadLog.kind == "received",
        )
        .scalar()
    )
    previews = _preview_names(
        course_class,
        assignment,
        {
            "naming_template": assignment.naming_template,
            "allowed_exts": assignment.ext_list,
        },
    )
    from ..services.operations import class_usage, MiB

    reminder = None
    if missing:
        due = (
            f"{fmt_local(assignment.deadline, '%m月%d日 %H:%M')}"
            if assignment.deadline
            else "以课程通知为准"
        )
        listed = "、".join(f"{s.name}（{s.student_no}）" for s in missing[:20])
        more = f" 等 {len(missing)} 人" if len(missing) > 20 else ""
        reminder = (
            f"【作业提醒】《{assignment.title}》截止 {due}，"
            f"目前还有 {len(missing)} 位同学未提交：{listed}{more}。"
            f"请在「作业通」中提交，并以提交回执上的编号与 SHA-256 为准。"
        )
    return render_template(
        "teacher/assignment_detail.html",
        used_mb=class_usage(assignment.class_id) / MiB,
        reminder=reminder,
        assignment=assignment,
        course_class=course_class,
        students=students,
        latest=latest,
        missing=missing,
        stats=stats,
        logs=logs,
        teachers=teachers,
        last_batch=last_batch,
        pending=db.session.query(DownloadLog.batch_id, func.count(DownloadLog.id)).filter_by(
            assignment_id=assignment.id, teacher_id=current_user.id, kind="pending"
        ).group_by(DownloadLog.batch_id).order_by(func.max(DownloadLog.id).desc()).limit(5).all(),
        previews=previews,
    )


@teacher_bp.route("/assignments/<int:assignment_id>/status", methods=["POST"])
@teacher_required
def assignment_status(assignment_id: int):
    assignment = owned_assignment_or_404(assignment_id)
    action = request.form.get("action")
    if action == "publish":
        assignment.status = ASSIGNMENT_PUBLISHED
        message = "作业已发布，学生现在可以提交。"
    elif action == "close":
        assignment.status = ASSIGNMENT_CLOSED
        message = "作业已关闭，学生不能再提交。"
    else:
        abort(400)
    audit.log_action(
        "ASSIGNMENT_STATUS",
        target_type="assignment",
        target_id=assignment.id,
        detail={"status": assignment.status},
    )
    db.session.commit()
    flash(message, "success")
    return redirect(url_for("teacher.assignment_detail", assignment_id=assignment.id))


def _submission_or_404(submission_id: int) -> Submission:
    submission = db.session.get(Submission, submission_id)
    if submission is None or submission.assignment.course_class.teacher_id != current_user.id:
        abort(404)
    return submission


@teacher_bp.route("/submissions/<int:submission_id>/download")
@teacher_required
def download_submission(submission_id: int):
    submission = _submission_or_404(submission_id)
    fid = request.args.get("file_id", type=int)
    file = next((f for f in submission.files if f.id == fid), None) if fid else submission.file
    if not submission.is_effective or file is None or storage.file_missing(file.relative_path):
        flash("文件在磁盘上不存在，可能已被清理，请联系管理员。", "danger")
        return redirect(url_for("teacher.assignment_detail", assignment_id=submission.assignment_id))
    path = storage.absolute_path(file.relative_path)
    db.session.add(
        DownloadLog(
            teacher_id=current_user.id,
            assignment_id=submission.assignment_id,
            submission_id=submission.id,
            file_id=file.id,
            kind="single",
        )
    )
    audit.log_action(
        "FILE_DOWNLOAD",
        target_type="submission",
        target_id=submission.id,
        detail={"file": file.stored_name, "student_no": submission.student.student_no},
    )
    db.session.commit()
    return send_file(
        path,
        as_attachment=True,
        download_name=file.stored_name,
        mimetype="application/octet-stream",
    )


@teacher_bp.route("/submissions/<int:submission_id>/preview")
@teacher_required
def preview_submission(submission_id: int):
    """教师端在线核对：直接在浏览器里看，不产生"已下载"台账。"""
    submission = _submission_or_404(submission_id)
    fid = request.args.get("file_id", type=int)
    file = next((f for f in submission.files if f.id == fid), None) if fid else submission.file
    if not submission.is_effective or file is None or storage.file_missing(file.relative_path):
        abort(404)
    mimetype = storage.preview_mime(file.ext)
    if mimetype is None:
        abort(415)
    path = storage.absolute_path(file.relative_path)
    audit.log_action(
        "FILE_PREVIEW",
        target_type="submission",
        target_id=submission.id,
        detail={"file": file.stored_name, "student_no": submission.student.student_no},
    )
    db.session.commit()
    return storage.inline_response(path, mimetype, file.stored_name)


@teacher_bp.route("/assignments/<int:assignment_id>/download")
@teacher_required
def download_zip(assignment_id: int):
    assignment = owned_assignment_or_404(assignment_id)
    mode = request.args.get("mode", "all")
    acknowledged = {r.file_id for r in DownloadLog.query.filter_by(
        teacher_id=current_user.id, assignment_id=assignment.id, kind="received"
    )} if mode == "new" else set()
    chosen = [sub for sub in effective_submissions(assignment).values()
              if any(f.id not in acknowledged for f in sub.files)]
    retry = request.args.get("retry")
    if retry:
        expected = {r.file_id for r in DownloadLog.query.filter_by(assignment_id=assignment.id,
                    teacher_id=current_user.id, batch_id=retry, kind="pending")}
        if not expected:
            abort(404)
        chosen = [sub for sub in effective_submissions(assignment).values()
                  if any(f.id in expected for f in sub.files)]
        if {f.id for sub in chosen for f in sub.files} != expected:
            flash("该批次已有撤回或更新，请重新获取最新提交。", "warning")
            return redirect(url_for("teacher.assignment_detail", assignment_id=assignment.id))
    if not chosen:
        flash("没有可下载的提交（增量模式下可能自上次下载后没有新提交）。", "warning")
        return redirect(url_for("teacher.assignment_detail", assignment_id=assignment.id))

    try:
        buffer, count = exports.build_submission_zip(
            assignment.course_class, assignment, sorted(chosen, key=lambda s: s.student.student_no)
        )
    except storage.StorageError as exc:
        flash(str(exc), "danger")
        return redirect(url_for("teacher.assignment_detail", assignment_id=assignment.id))

    batch_id = retry or str(uuid.uuid4())
    if not retry:
        for submission in chosen:
            for file in submission.files:
                db.session.add(
                    DownloadLog(
                        teacher_id=current_user.id,
                        assignment_id=assignment.id,
                        submission_id=submission.id,
                        file_id=file.id if file else None,
                        batch_id=batch_id,
                        kind="pending",
                    )
                )
    audit.log_action(
        "DOWNLOAD_BATCH",
        target_type="assignment",
        target_id=assignment.id,
        detail={"count": count, "mode": mode, "batch_id": batch_id},
    )
    db.session.commit()

    stamp = utcnow().strftime("%Y%m%d%H%M")
    label = "new" if mode == "new" else "all"
    name = f"{assignment.course_class.code}_{assignment.folder_name}_{label}_{stamp}_{batch_id[:12]}.zip"
    return send_file(buffer, as_attachment=True, download_name=name, mimetype="application/zip")


@teacher_bp.route("/assignments/<int:assignment_id>/download-manifest", methods=["POST"])
@teacher_required
def download_manifest(assignment_id: int):
    """按教师手上的 manifest.csv 核对班级、作业、学号、版本、文件名与哈希。

    用于换电脑/重装/多人协作后，凭上次下载的清单恢复“哪些已经拿过”，
    不依赖本机台账时间游标。
    """
    assignment = owned_assignment_or_404(assignment_id)
    upload = request.files.get("manifest")
    if upload is None or not upload.filename:
        flash("请选择上次下载的 manifest.csv。", "warning")
        return redirect(url_for("teacher.assignment_detail", assignment_id=assignment.id))
    if not upload.filename.lower().endswith(".csv"):
        flash("清单必须是 manifest.csv。", "danger")
        return redirect(url_for("teacher.assignment_detail", assignment_id=assignment.id))

    try:
        text = upload.stream.read().decode("utf-8-sig")
        reader = csv.DictReader(io.StringIO(text))
        field = next(
            (name for name in (reader.fieldnames or []) if name.strip().lower() in {"sha-256", "sha256"}),
            None,
        )
        if field is None:
            raise ValueError("清单缺少 SHA-256 列")
        if not {"班级", "作业", "学号", "版本", "最终文件名"}.issubset(reader.fieldnames):
            raise ValueError("需要完整的系统清单，不能仅凭哈希判断提交人")
        known = {(r["班级"], r["作业"], r["学号"], r["版本"], r["最终文件名"], r[field].strip().lower())
                 for r in reader if r.get(field)}
    except (UnicodeDecodeError, ValueError, csv.Error) as exc:
        flash(f"清单无法解析：{exc}", "danger")
        return redirect(url_for("teacher.assignment_detail", assignment_id=assignment.id))

    if not known:
        flash("清单里没有可用的 SHA-256。", "warning")
        return redirect(url_for("teacher.assignment_detail", assignment_id=assignment.id))

    latest = effective_submissions(assignment)
    chosen = [
        submission
        for submission in latest.values()
        if any((assignment.course_class.name, assignment.title, submission.student.student_no,
                f"v{submission.version}", f.stored_name, f.sha256.lower()) not in known
               for f in submission.files)
    ]
    if not chosen:
        flash("清单内的文件都已下载过，没有新的提交。", "info")
        return redirect(url_for("teacher.assignment_detail", assignment_id=assignment.id))

    try:
        buffer, count = exports.build_submission_zip(
            assignment.course_class, assignment, sorted(chosen, key=lambda s: s.student.student_no)
        )
    except storage.StorageError as exc:
        flash(str(exc), "danger")
        return redirect(url_for("teacher.assignment_detail", assignment_id=assignment.id))

    batch_id = str(uuid.uuid4())
    for submission in chosen:
        for file in submission.files:
            db.session.add(
                DownloadLog(
                    teacher_id=current_user.id,
                    assignment_id=assignment.id,
                    submission_id=submission.id,
                    file_id=file.id if file else None,
                    batch_id=batch_id,
                    kind="manifest",
                )
            )
    audit.log_action(
        "DOWNLOAD_BATCH",
        target_type="assignment",
        target_id=assignment.id,
        detail={"count": count, "mode": "manifest", "known_hashes": len(known), "batch_id": batch_id},
    )
    db.session.commit()

    stamp = utcnow().strftime("%Y%m%d%H%M")
    name = f"{assignment.course_class.code}_{assignment.folder_name}_manifest_{stamp}_{batch_id[:12]}.zip"
    return send_file(buffer, as_attachment=True, download_name=name, mimetype="application/zip")


@teacher_bp.route("/assignments/<int:assignment_id>/export.xlsx")
@teacher_required
def export_submissions(assignment_id: int):
    assignment = owned_assignment_or_404(assignment_id)
    latest = effective_submissions(assignment)
    rows = []
    for submission in sorted(latest.values(), key=lambda s: s.student.student_no):
        for file in submission.files:
            rows.append(
                {
                    "student_no": submission.student.student_no,
                    "name": submission.student.name,
                    "version": submission.version,
                    "submitted_at": fmt_local(submission.submitted_at, "%Y-%m-%d %H:%M:%S"),
                    "is_late": submission.is_late,
                    "stored_name": file.stored_name if file else "",
                    "size_bytes": file.size_bytes if file else 0,
                    "sha256": file.sha256 if file else "",
                    "status_label": submission.status_label,
                }
            )
    buffer = exports.submissions_workbook(assignment, rows)
    audit.log_action(
        "EXPORT_SUBMISSIONS",
        target_type="assignment",
        target_id=assignment.id,
        detail={"count": len(rows)},
    )
    db.session.commit()
    name = f"{assignment.course_class.code}_{assignment.folder_name}_提交记录.xlsx"
    return send_file(
        buffer,
        as_attachment=True,
        download_name=name,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


@teacher_bp.route("/assignments/<int:assignment_id>/missing.xlsx")
@teacher_required
def export_missing(assignment_id: int):
    assignment = owned_assignment_or_404(assignment_id)
    students = students_of(assignment.course_class)
    submitted_ids = set(effective_submissions(assignment))
    buffer = exports.missing_workbook(
        assignment.course_class, assignment, students, submitted_ids
    )
    missing_count = len([s for s in students if s.id not in submitted_ids])
    audit.log_action(
        "EXPORT_MISSING",
        target_type="assignment",
        target_id=assignment.id,
        detail={"missing": missing_count},
    )
    db.session.commit()
    name = f"{assignment.course_class.code}_{assignment.folder_name}_未提交名单.xlsx"
    return send_file(
        buffer,
        as_attachment=True,
        download_name=name,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


@teacher_bp.route("/assignments/<int:assignment_id>/download-log")
@teacher_required
def download_logs(assignment_id: int):
    assignment = owned_assignment_or_404(assignment_id)
    logs = (
        DownloadLog.query.filter_by(assignment_id=assignment.id)
        .order_by(DownloadLog.created_at.desc())
        .limit(300)
        .all()
    )
    teacher_ids = {log.teacher_id for log in logs}
    teachers = (
        {u.id: u.display_name for u in User.query.filter(User.id.in_(teacher_ids)).all()}
        if teacher_ids
        else {}
    )
    submissions = {
        s.id: s
        for s in Submission.query.filter(
            Submission.id.in_({log.submission_id for log in logs})
        ).all()
    } if logs else {}
    return render_template(
        "teacher/download_log.html",
        assignment=assignment,
        logs=logs,
        teachers=teachers,
        submissions=submissions,
    )

@teacher_bp.post("/assignments/<int:assignment_id>/received/<batch>")
@teacher_required
def received(assignment_id, batch):
    assignment = owned_assignment_or_404(assignment_id)
    rows = DownloadLog.query.filter_by(teacher_id=current_user.id, assignment_id=assignment.id,
                                       batch_id=batch, kind="pending").all()
    if not rows:
        abort(404)
    for row in rows:
        row.kind = "received"
    audit.log_action("BATCH_RECEIVED", target_type="assignment", target_id=assignment.id,
                     detail={"batch": batch, "files": len(rows)})
    db.session.commit()
    flash("已确认收齐，本批次附件将从增量下载中排除。", "success")
    return redirect(url_for("teacher.assignment_detail", assignment_id=assignment.id))

@teacher_bp.post("/classes/<int:class_id>/students/<int:student_id>/activation")
@teacher_required
def activation_code(class_id, student_id):
    from itsdangerous import URLSafeTimedSerializer
    course = owned_class_or_404(class_id)
    student = db.session.get(Student, student_id)
    if not student or course.id not in student.class_ids() or student.user.has_password():
        abort(404)
    user = student.user
    user.auth_version += 1
    audit.log_action("ISSUE_ACTIVATION", target_type="user", target_id=user.id)
    db.session.commit()
    token = URLSafeTimedSerializer(current_app.secret_key, salt="student-activation-v1").dumps(
        [user.id, user.auth_version])
    return render_template("teacher/code.html", student=student, token=token), 200, {"Cache-Control":"no-store"}
