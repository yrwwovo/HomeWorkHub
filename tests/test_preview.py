"""在线核对预览 + 提交进度看板。

业务动机：教室里没装 Office 的学生/教师也要能当场核对"交上去的是不是这份"，
所以预览走鉴权路由、只放行白名单类型，并且不产生"已下载"台账，
避免把"看了一眼"当成"已经收下"。
"""
import io

from app.extensions import db
from app.models import DownloadLog, Submission
from app.services import storage

from .conftest import login, make_user
from .test_submission import _submit


def _file_id(submission) -> int:
    return submission.files[0].id


def test_student_previews_own_pdf_inline(client, student, assignment):
    login(client, "202301001", "Student@2026")
    assert _submit(client, assignment).status_code == 302
    submission = Submission.query.one()

    response = client.get(
        f"/student/submissions/{submission.id}/files/{_file_id(submission)}/preview"
    )
    assert response.status_code == 200
    assert response.headers["Content-Type"].startswith("application/pdf")
    assert "attachment" not in response.headers.get("Content-Disposition", "")
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    response.close()


def test_student_cannot_preview_other_students_file(client, student, assignment, course_class):
    login(client, "202301001", "Student@2026")
    assert _submit(client, assignment).status_code == 302
    submission = Submission.query.one()
    client.post("/logout")

    other = make_user("202301009", "student", "Student@2026", "李雷")
    from app.models import Enrollment, Student

    classmate = Student(student_no="202301009", name="李雷", user_id=other.id)
    db.session.add(classmate)
    db.session.commit()
    db.session.add(Enrollment(class_id=course_class.id, student_id=classmate.id))
    db.session.commit()

    login(client, "202301009", "Student@2026")
    response = client.get(
        f"/student/submissions/{submission.id}/files/{_file_id(submission)}/preview"
    )
    assert response.status_code == 404


def test_preview_rejects_unlisted_extension(client, student, assignment):
    login(client, "202301001", "Student@2026")
    assignment.allowed_exts = "pdf,exe"
    db.session.commit()
    assert _submit(client, assignment, name="作业.exe", content=b"MZ test").status_code == 302
    submission = Submission.query.one()

    response = client.get(
        f"/student/submissions/{submission.id}/files/{_file_id(submission)}/preview"
    )
    assert response.status_code == 415


def test_teacher_preview_does_not_count_as_download(client, student, assignment):
    login(client, "202301001", "Student@2026")
    assert _submit(client, assignment).status_code == 302
    submission = Submission.query.one()
    client.post("/logout")

    login(client, "t001", "Teacher@2026")
    response = client.get(
        f"/teacher/submissions/{submission.id}/preview?file_id={_file_id(submission)}"
    )
    assert response.status_code == 200
    response.close()
    # 预览不是收件：下载台账里不应出现记录
    assert DownloadLog.query.count() == 0


def test_teacher_cannot_preview_other_class(client, student, assignment, teacher):
    login(client, "202301001", "Student@2026")
    assert _submit(client, assignment).status_code == 302
    submission = Submission.query.one()
    client.post("/logout")

    other = make_user("t002", "teacher", "Teacher@2026", "赵老师")
    login(client, "t002", "Teacher@2026")
    response = client.get(
        f"/teacher/submissions/{submission.id}/preview?file_id={_file_id(submission)}"
    )
    assert response.status_code == 404


def test_progress_board_shows_counts_and_reminder(client, student, assignment):
    login(client, "202301001", "Student@2026")
    assert _submit(client, assignment).status_code == 302
    client.post("/logout")

    login(client, "t001", "Teacher@2026")
    page = client.get(f"/teacher/assignments/{assignment.id}").get_data(as_text=True)
    assert "提交进度" in page
    assert "已交" in page
    # 只有一个学生且已提交，不应再出现"复制催交文案"
    assert "复制催交文案" not in page

    # 未提交名单非空时，看板给出可直接粘贴到微信/邮件的催交文案
    from app.models import Enrollment, Student

    second_user = make_user("202301002", "student", "Student@2026", "李雷")
    second = Student(student_no="202301002", name="李雷", user_id=second_user.id)
    db.session.add(second)
    db.session.commit()
    db.session.add(Enrollment(class_id=assignment.class_id, student_id=second.id))
    db.session.commit()

    page = client.get(f"/teacher/assignments/{assignment.id}").get_data(as_text=True)
    assert "复制催交文案" in page
    assert "李雷（202301002）" in page
    assert "《第一次作业》" in page
