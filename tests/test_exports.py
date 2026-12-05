"""导出与打包：Excel 表头/内容、ZIP 结构与 manifest。"""
import csv
import io
import zipfile

from openpyxl import load_workbook
from werkzeug.datastructures import FileStorage

from .conftest import login


def _submit(client, assignment, name="报告.pdf", content=b"%PDF-1.4 x"):
    return client.post(
        f"/student/assignments/{assignment.id}/submit",
        data={"files": (io.BytesIO(content), name)},
        content_type="multipart/form-data",
    )


def test_student_can_download_own_file(client, student, assignment):
    login(client, "202301001", "Student@2026")
    _submit(client, assignment)
    detail = client.get(f"/student/assignments/{assignment.id}").get_data(as_text=True)
    assert "下载核对" in detail

    from app.models import Submission

    submission = Submission.query.one()
    file = submission.file
    response = client.get(f"/student/submissions/{submission.id}/files/{file.id}")
    assert response.status_code == 200
    assert response.data == b"%PDF-1.4 x"
    disposition = response.headers["Content-Disposition"]
    assert "filename*=UTF-8''" in disposition
    from urllib.parse import unquote

    assert unquote(disposition.split("filename*=UTF-8''")[1]) == file.stored_name


def test_student_cannot_download_others_file(client, student, assignment, teacher):
    login(client, "202301001", "Student@2026")
    _submit(client, assignment)
    from app.extensions import db
    from app.models import Submission, SubmissionFile, User
    from app.services import storage

    other_user = User(username="202301002", display_name="李四", role="student")
    other_user.set_password("Student@2026")
    db.session.add(other_user)
    db.session.commit()
    from app.models import Student

    other = Student(student_no="202301002", name="李四", user_id=other_user.id)
    db.session.add(other)
    db.session.commit()
    stolen = Submission(assignment_id=assignment.id, student_id=other.id, version=1, status="submitted")
    db.session.add(stolen)
    db.session.flush()
    stored = storage.save_upload(
        FileStorage(stream=io.BytesIO(b"secret"), filename="s.pdf"),
        "JINR2301/hw01",
        "s.pdf",
    )
    stolen_file = SubmissionFile(
        submission_id=stolen.id,
        original_name="s.pdf",
        stored_name=stored["stored_name"],
        relative_path=stored["relative_path"],
        ext="pdf",
        size_bytes=stored["size_bytes"],
        sha256=stored["sha256"],
    )
    db.session.add(stolen_file)
    db.session.commit()

    response = client.get(f"/student/submissions/{stolen.id}/files/{stolen_file.id}")
    assert response.status_code == 404


def test_submissions_export_has_headers_and_row(client, student, assignment):
    login(client, "202301001", "Student@2026")
    _submit(client, assignment)
    client.post("/logout")

    login(client, "t001", "Teacher@2026")
    response = client.get(f"/teacher/assignments/{assignment.id}/export.xlsx")
    assert response.status_code == 200
    workbook = load_workbook(io.BytesIO(response.data))
    sheet = workbook.active
    values = [[cell.value for cell in row] for row in sheet.iter_rows()]
    flat = [v for row in values for v in row if v]
    assert "学号" in flat and "姓名" in flat and "SHA-256" in flat
    assert "202301001" in flat


def test_missing_export_lists_non_submitters(client, student, assignment):
    login(client, "t001", "Teacher@2026")
    response = client.get(f"/teacher/assignments/{assignment.id}/missing.xlsx")
    assert response.status_code == 200
    workbook = load_workbook(io.BytesIO(response.data))
    flat = [cell.value for row in workbook.active.iter_rows() for cell in row if cell.value]
    assert "202301001" in flat


def test_import_template_download(client, teacher, course_class):
    login(client, "t001", "Teacher@2026")
    response = client.get(f"/teacher/classes/{course_class.id}/students/import/template.xlsx")
    assert response.status_code == 200
    workbook = load_workbook(io.BytesIO(response.data))
    header = [cell.value for cell in next(workbook.active.iter_rows())]
    assert header[:2] == ["学号", "姓名"]


def test_zip_contains_manifest_and_stored_name(client, student, assignment):
    login(client, "202301001", "Student@2026")
    _submit(client, assignment)
    client.post("/logout")

    login(client, "t001", "Teacher@2026")
    response = client.get(f"/teacher/assignments/{assignment.id}/download?mode=all")
    assert response.status_code == 200
    with zipfile.ZipFile(io.BytesIO(response.data)) as archive:
        names = archive.namelist()
        manifest_name = next(n for n in names if n.endswith("manifest.csv"))
        payload = archive.read(manifest_name).decode("utf-8-sig")
        rows = list(csv.reader(io.StringIO(payload)))
        assert rows[0][:3] == ["班级", "学号", "姓名"]
        assert any("202301001" in row for row in rows[1:])
        from app.models import Submission

        stored_name = Submission.query.one().file.stored_name
        assert any(n.endswith(stored_name) for n in names if not n.endswith("manifest.csv"))
