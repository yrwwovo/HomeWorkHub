"""学生名单导入：xlsx 解析、行校验、确认导入。"""
import io

from openpyxl import Workbook

from app.extensions import db
from app.models import Enrollment, Student, User

from .conftest import login


def _workbook(rows) -> io.BytesIO:
    wb = Workbook()
    ws = wb.active
    ws.append(["学号", "姓名"])
    for row in rows:
        ws.append(list(row))
    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer


def test_import_creates_accounts_with_temp_password(client, teacher, course_class):
    login(client, "t001", "Teacher@2026")
    buffer = _workbook([("202301010", "张三"), ("202301011", "李四")])
    response = client.post(
        f"/teacher/classes/{course_class.id}/students/import",
        data={"file": (buffer, "名单.xlsx")},
        content_type="multipart/form-data",
    )
    assert response.status_code == 302
    preview_url = response.headers["Location"]
    assert "/import/" in preview_url

    preview = client.get(preview_url)
    assert preview.status_code == 200
    assert "张三" in preview.get_data(as_text=True)

    response = client.post(preview_url, data={"issue_passwords": "on"})
    assert response.status_code == 200
    assert Student.query.count() == 2

    created = Student.query.filter_by(student_no="202301010").first()
    assert created is not None
    assert created.user.must_change_password is True
    assert Enrollment.query.filter_by(class_id=course_class.id, student_id=created.id).count() == 1


def test_import_rejects_bad_header(client, teacher, course_class):
    login(client, "t001", "Teacher@2026")
    wb = Workbook()
    ws = wb.active
    ws.append(["编号", "名字"])
    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)

    response = client.post(
        f"/teacher/classes/{course_class.id}/students/import",
        data={"file": (buffer, "bad.xlsx")},
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert Student.query.count() == 0


def test_import_validates_rows(client, teacher, course_class):
    login(client, "t001", "Teacher@2026")
    buffer = _workbook([("", "无学号"), ("202301012", "")])
    response = client.post(
        f"/teacher/classes/{course_class.id}/students/import",
        data={"file": (buffer, "rows.xlsx")},
        content_type="multipart/form-data",
    )
    assert response.status_code == 400
    assert Student.query.count() == 0
