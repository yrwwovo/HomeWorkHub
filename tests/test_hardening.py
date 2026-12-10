"""部署加固与可核对性的回归测试。"""
import csv
import io
import zipfile
from datetime import timedelta

import pytest
from sqlalchemy import text

from app import create_app
from app.extensions import db
from app.models import ASSIGNMENT_PUBLISHED, Assignment, AuditLog, CourseClass, Enrollment, Student, Submission
from app.services import naming
from app.utils import utcnow
from tests.conftest import login, make_user, pdf_upload


def _submit(client, assignment_id, name="报告.pdf", content=b"%PDF-1.4 test"):
    return client.post(
        f"/student/assignments/{assignment_id}/submit",
        data={"files": (pdf_upload(name, content), name), "note": ""},
        content_type="multipart/form-data",
    )


def test_archived_class_hides_assignments(client, student, assignment, course_class):
    course_class.is_archived = True
    db.session.commit()
    login(client, "202301001", "Student@2026")
    dashboard = client.get("/student/")
    assert "第一次作业" not in dashboard.get_data(as_text=True)
    assert client.get(f"/student/assignments/{assignment.id}").status_code == 404


def test_invalid_deadline_is_rejected(app, client, teacher, course_class):
    login(client, "t001", "Teacher@2026")
    response = client.post(
        f"/teacher/classes/{course_class.id}/assignments/new",
        data={
            "title": "坏日期作业",
            "deadline": "2026-13-45 99:99",
            "max_size_mb": "5",
            "max_files": "1",
            "allowed_exts": ["pdf"],
            "naming_template": "{student_no}_{name}",
            "folder_name": "bad-date",
        },
    )
    assert response.status_code == 400
    assert Assignment.query.filter_by(title="坏日期作业").first() is None


def test_xff_is_ignored_without_trusted_proxy(client, teacher):
    client.post(
        "/login",
        data={"username": "t001", "password": "wrong"},
        headers={"X-Forwarded-For": "203.0.113.9"},
    )
    entry = AuditLog.query.filter_by(action="LOGIN_FAILED").first()
    assert entry.ip == "127.0.0.1"


def test_trusted_proxy_uses_rightmost_untrusted_hop(tmp_path):
    application = create_app(
        {
            "TESTING": True,
            "WTF_CSRF_ENABLED": False,
            "SECRET_KEY": "test-secret",
            "SQLALCHEMY_DATABASE_URI": "sqlite://",
            "UPLOAD_ROOT": str(tmp_path / "uploads"),
            "TRASH_ROOT": str(tmp_path / "trash"),
            "TMP_ROOT": str(tmp_path / "tmp"),
            "TRUSTED_PROXIES": ("10.0.0.1",),
        }
    )
    with application.app_context():
        db.create_all()
    with application.test_client() as test_client:
        response = test_client.post(
            "/login",
            data={"username": "nobody", "password": "wrong"},
            environ_overrides={"REMOTE_ADDR": "10.0.0.1"},
            headers={"X-Forwarded-For": "203.0.113.7, 10.0.0.1"},
        )
        assert response.status_code == 401
        with application.app_context():
            entry = AuditLog.query.filter_by(action="LOGIN_FAILED").first()
            assert entry.ip == "203.0.113.7", entry.ip


def test_global_ip_throttle_blocks_username_switching(tmp_path):
    application = create_app(
        {
            "TESTING": True,
            "WTF_CSRF_ENABLED": False,
            "SECRET_KEY": "test-secret",
            "SQLALCHEMY_DATABASE_URI": "sqlite://",
            "UPLOAD_ROOT": str(tmp_path / "uploads"),
            "TRASH_ROOT": str(tmp_path / "trash"),
            "TMP_ROOT": str(tmp_path / "tmp"),
            "LOGIN_MAX_FAILURES": 3,
            "LOGIN_IP_MAX_FAILURES": 3,
        }
    )
    with application.app_context():
        db.create_all()
        make_user("t001", "teacher", "Teacher@2026", "王老师")
        db.session.commit()
    with application.test_client() as test_client:
        for username in ("u1", "u2", "u3"):
            test_client.post("/login", data={"username": username, "password": "bad"})
        response = test_client.post("/login", data={"username": "t001", "password": "Teacher@2026"})
        assert response.status_code == 429
        assert "该来源尝试次数过多" in response.get_data(as_text=True)


def test_content_length_too_small_refuses_to_start(tmp_path):
    with pytest.raises(RuntimeError, match="MAX_CONTENT_LENGTH"):
        create_app(
            {
                "SQLALCHEMY_DATABASE_URI": "sqlite://",
                "MAX_CONTENT_LENGTH": 25 * 1024 * 1024,
                "UPLOAD_ROOT": str(tmp_path / "uploads"),
                "TRASH_ROOT": str(tmp_path / "trash"),
                "TMP_ROOT": str(tmp_path / "tmp"),
            }
        )


def test_wal_is_enabled_for_file_database(tmp_path):
    db_path = (tmp_path / "wal.db").as_posix()
    application = create_app(
        {
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": f"sqlite:///{db_path}",
            "UPLOAD_ROOT": str(tmp_path / "uploads"),
            "TRASH_ROOT": str(tmp_path / "trash"),
            "TMP_ROOT": str(tmp_path / "tmp"),
        }
    )
    with application.app_context():
        db.create_all()
        assert db.session.execute(text("PRAGMA journal_mode")).scalar() == "wal"


def test_receipt_page_and_json(client, student, assignment):
    login(client, "202301001", "Student@2026")
    _submit(client, assignment.id)
    submission = Submission.query.filter_by(student_id=student.id).one()
    page = client.get(f"/student/submissions/{submission.id}/receipt")
    assert page.status_code == 200
    assert "提交回执" in page.get_data(as_text=True)
    data = client.get(f"/student/submissions/{submission.id}/receipt?format=json").get_json()
    assert data["student_no"] == "202301001"
    assert data["version"] == 1
    assert len(data["files"][0]["sha256"]) == 64


def test_manifest_reconcile_only_packs_unseen(client, teacher, course_class, assignment, student):
    second_user = make_user("202301002", "student", "Student@2026", "李雷")
    second = Student(student_no="202301002", name="李雷", user_id=second_user.id)
    db.session.add(second)
    db.session.commit()
    db.session.add(Enrollment(class_id=course_class.id, student_id=second.id))
    db.session.commit()

    login(client, "202301001", "Student@2026")
    _submit(client, assignment.id, "一.pdf", b"%PDF-1.4 first")
    client.post("/logout")

    login(client, "202301002", "Student@2026")
    _submit(client, assignment.id, "二.pdf", b"%PDF-1.4 second")
    client.post("/logout")

    login(client, "t001", "Teacher@2026")
    first = client.get(f"/teacher/assignments/{assignment.id}/download?mode=all")
    assert first.status_code == 200
    with zipfile.ZipFile(io.BytesIO(first.data)) as bundle:
        manifest_name = next(n for n in bundle.namelist() if n.endswith("manifest.csv"))
        manifest = bundle.read(manifest_name).decode("utf-8-sig")

    no_new = client.post(
        f"/teacher/assignments/{assignment.id}/download-manifest",
        data={"manifest": (io.BytesIO(manifest.encode("utf-8-sig")), "manifest.csv")},
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert "没有新的提交" in no_new.get_data(as_text=True)

    rows = list(csv.DictReader(io.StringIO(manifest)))
    trimmed_buffer = io.StringIO()
    writer = csv.DictWriter(trimmed_buffer, fieldnames=rows[0].keys())
    writer.writeheader()
    writer.writerow(rows[0])
    trimmed = trimmed_buffer.getvalue()
    only_one = client.post(
        f"/teacher/assignments/{assignment.id}/download-manifest",
        data={"manifest": (io.BytesIO(trimmed.encode("utf-8")), "manifest.csv")},
        content_type="multipart/form-data",
    )
    assert only_one.status_code == 200
    with zipfile.ZipFile(io.BytesIO(only_one.data)) as bundle:
        names = [n for n in bundle.namelist() if n.endswith(".pdf")]
    assert len(names) == 1


def test_naming_date_uses_local_clock(monkeypatch):
    import app.services.naming as naming_module

    called = {}

    def fake_now():
        called["ok"] = True
        from datetime import datetime

        return datetime(2026, 12, 31, 23, 30)

    monkeypatch.setattr(naming_module, "now_local", fake_now)
    context = naming.build_context(
        type("C", (), {"name": "班级", "code": "C1"})(),
        type("S", (), {"student_no": "001", "name": "张三"})(),
        None,
        1,
    )
    assert context["date"] == "20261231"
    assert called["ok"]
