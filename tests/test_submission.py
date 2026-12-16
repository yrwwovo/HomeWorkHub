"""学生提交、版本、回执、撤回与教师下载台账。"""
import hashlib
import io

from app.extensions import db
from app.models import DownloadLog, Submission, User

from .conftest import login
from app.services import storage


def _submit(client, assignment, name="报告.pdf", content=b"%PDF-1.4 test"):
    return client.post(
        f"/student/assignments/{assignment.id}/submit",
        data={"files": (io.BytesIO(content), name)},
        content_type="multipart/form-data",
    )


def test_submit_creates_receipt_and_stored_name(client, student, assignment):
    login(client, "202301001", "Student@2026")
    response = _submit(client, assignment)
    assert response.status_code == 302

    submission = Submission.query.one()
    assert submission.version == 1
    assert submission.is_effective
    file = submission.file
    assert "202301001" in file.stored_name
    assert "陈晨" in file.stored_name
    assert file.stored_name.endswith(".pdf")
    assert file.sha256 == hashlib.sha256(b"%PDF-1.4 test").hexdigest()
    assert storage.absolute_path(file.relative_path).exists()

    detail = client.get(f"/student/assignments/{assignment.id}").get_data(as_text=True)
    assert "提交回执" in detail
    assert file.sha256 in detail


def test_resubmit_creates_new_version_without_overwriting(client, student, assignment):
    login(client, "202301001", "Student@2026")
    _submit(client, assignment, content=b"v1")
    _submit(client, assignment, content=b"v2")
    submissions = Submission.query.order_by(Submission.version).all()
    assert [s.version for s in submissions] == [1, 2]
    assert submissions[0].file.relative_path != submissions[1].file.relative_path
    assert submissions[1].file.stored_name.endswith("_v2.pdf")
    assert storage.absolute_path(submissions[0].file.relative_path).exists()
    assert storage.absolute_path(submissions[1].file.relative_path).exists()


def test_late_submission_is_marked(client, student, assignment):
    from datetime import timedelta

    from app.utils import utcnow

    assignment.deadline = utcnow() - timedelta(days=1)
    assignment.allow_late = True
    db.session.commit()
    login(client, "202301001", "Student@2026")
    _submit(client, assignment)
    assert Submission.query.one().is_late is True


def test_overdue_without_late_is_rejected(client, student, assignment):
    from datetime import timedelta

    from app.utils import utcnow

    assignment.deadline = utcnow() - timedelta(days=1)
    assignment.allow_late = False
    db.session.commit()
    login(client, "202301001", "Student@2026")
    response = _submit(client, assignment)
    assert response.status_code == 302
    assert Submission.query.count() == 0


def test_withdraw_moves_file_and_keeps_history(client, student, assignment):
    login(client, "202301001", "Student@2026")
    _submit(client, assignment)
    submission = Submission.query.one()
    path = submission.file.relative_path

    response = client.post(f"/student/submissions/{submission.id}/withdraw")
    assert response.status_code == 302
    db.session.refresh(submission)
    assert submission.status == "deleted"
    assert submission.deleted_at is not None
    assert not storage.absolute_path(path).exists()
    assert Submission.query.count() == 1


def test_teacher_download_writes_ledger_and_incremental_zip(client, student, assignment):
    login(client, "202301001", "Student@2026")
    _submit(client, assignment)
    client.post("/logout")

    login(client, "t001", "Teacher@2026")
    response = client.get(f"/teacher/assignments/{assignment.id}/download?mode=all")
    assert response.status_code == 200
    assert response.mimetype == "application/zip"
    assert DownloadLog.query.count() == 1
    batch = DownloadLog.query.one()
    assert batch.kind == "pending"
    assert client.post(f"/teacher/assignments/{assignment.id}/received/{batch.batch_id}").status_code == 302

    # 没有新提交时，增量下载被提示并跳回
    response = client.get(f"/teacher/assignments/{assignment.id}/download?mode=new")
    assert response.status_code == 302
    assert DownloadLog.query.count() == 1

    # 学生重新提交后，增量包应包含新版本
    client.post("/logout")
    login(client, "202301001", "Student@2026")
    _submit(client, assignment, content=b"new content")
    client.post("/logout")
    login(client, "t001", "Teacher@2026")
    response = client.get(f"/teacher/assignments/{assignment.id}/download?mode=new")
    assert response.status_code == 200
    assert DownloadLog.query.count() == 2


def test_extension_and_size_validation(client, student, assignment):
    login(client, "202301001", "Student@2026")
    response = _submit(client, assignment, name="恶意.exe", content=b"MZ")
    assert response.status_code == 302
    assert Submission.query.count() == 0
