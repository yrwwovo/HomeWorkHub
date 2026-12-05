"""pytest 公共夹具：临时上传目录 + 内存数据库 + 常用工厂。"""
import io

import pytest
from werkzeug.datastructures import FileStorage

from app import create_app
from app.extensions import db
from app.models import (
    ASSIGNMENT_PUBLISHED,
    Enrollment,
    Assignment,
    CourseClass,
    Student,
    User,
)
from app.utils import utcnow
from datetime import timedelta
from app.services import security


@pytest.fixture(autouse=True)
def _reset_throttle():
    security.clear_all()
    yield
    security.clear_all()


@pytest.fixture
def app(tmp_path):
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
        }
    )
    with application.app_context():
        db.create_all()
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def make_user(username: str, role: str, password: str, name: str = "") -> User:
    user = User(username=username, display_name=name or username, role=role)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    return user


@pytest.fixture
def teacher(app):
    return make_user("t001", "teacher", "Teacher@2026", "王老师")


@pytest.fixture
def admin(app):
    return make_user("admin", "admin", "Admin@2026", "系统管理员")


@pytest.fixture
def course_class(teacher):
    course_class = CourseClass(name="金融工程 2301 班", code="JINR2301", teacher_id=teacher.id)
    db.session.add(course_class)
    db.session.commit()
    return course_class


@pytest.fixture
def student(course_class):
    user = make_user("202301001", "student", "Student@2026", "陈晨")
    student = Student(student_no="202301001", name="陈晨", user_id=user.id)
    db.session.add(student)
    db.session.commit()
    db.session.add(Enrollment(class_id=course_class.id, student_id=student.id))
    db.session.commit()
    return student


@pytest.fixture
def assignment(course_class, teacher):
    assignment = Assignment(
        class_id=course_class.id,
        title="第一次作业",
        description="提交报告",
        deadline=utcnow() + timedelta(days=7),
        allowed_exts="pdf,docx,zip",
        max_size_mb=5,
        max_files=1,
        naming_template="{class}_{student_no}_{name}_{assignment}",
        folder_name="hw01",
        status=ASSIGNMENT_PUBLISHED,
        created_by=teacher.id,
    )
    db.session.add(assignment)
    db.session.commit()
    return assignment


def login(client, username: str, password: str):
    return client.post("/login", data={"username": username, "password": password})


def pdf_upload(name: str = "报告.pdf", content: bytes = b"%PDF-1.4 test") -> FileStorage:
    return FileStorage(stream=io.BytesIO(content), filename=name, content_type="application/pdf")
