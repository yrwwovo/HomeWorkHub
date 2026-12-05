"""登录、失败锁定、角色跳转与首登改密。"""
from app.models import User

from .conftest import login, make_user


def test_teacher_login_redirects_dashboard(client, teacher):
    response = login(client, "t001", "Teacher@2026")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/teacher/")


def test_wrong_password_returns_error(client, teacher):
    response = login(client, "t001", "wrong")
    assert response.status_code == 401
    assert "用户名或密码错误" in response.get_data(as_text=True)


def test_account_locks_after_limit(client, teacher, app):
    app.config["LOGIN_MAX_FAILURES"] = 3
    for _ in range(3):
        login(client, "t001", "wrong")
    response = login(client, "t001", "Teacher@2026")
    assert response.status_code == 429


def test_student_cannot_open_teacher_pages(client, student, teacher):
    login(client, "202301001", "Student@2026")
    assert client.get("/teacher/").status_code == 403


def test_anonymous_redirected_to_login(client):
    response = client.get("/teacher/")
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_forced_password_change_blocks_other_pages(client):
    make_user("t002", "teacher", "Teacher@2026", "李老师")
    user = User.query.filter_by(username="t002").first()
    user.must_change_password = True
    from app.extensions import db

    db.session.commit()
    login(client, "t002", "Teacher@2026")
    response = client.get("/teacher/classes")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/change-password")


def _passwordless_student(username="202301009", name="测试学生"):
    from app.extensions import db
    from app.models import Student

    user = User(username=username, display_name=name, role="student", must_change_password=True)
    db.session.add(user)
    db.session.flush()
    student = Student(student_no=username, name=name, user_id=user.id)
    db.session.add(student)
    db.session.commit()
    return user, student


def test_activate_rejects_wrong_name(client):
    _passwordless_student()
    response = client.post(
        "/activate",
        data={
            "username": "202301009",
            "name": "冒名者",
            "password": "NewPass@2026",
            "confirm_password": "NewPass@2026",
        },
    )
    assert response.status_code == 400
    assert "学号与姓名不匹配" in response.get_data(as_text=True)


def test_activate_sets_password_then_login(client):
    _passwordless_student()
    response = client.post(
        "/activate",
        data={
            "username": "202301009",
            "name": "测试学生",
            "password": "NewPass@2026",
            "confirm_password": "NewPass@2026",
        },
    )
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")
    user = User.query.filter_by(username="202301009").first()
    assert user.has_password()
    assert user.must_change_password is False

    response = login(client, "202301009", "NewPass@2026")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/student/")


def test_activate_rejects_weak_password(client):
    _passwordless_student()
    response = client.post(
        "/activate",
        data={
            "username": "202301009",
            "name": "测试学生",
            "password": "12345678",
            "confirm_password": "12345678",
        },
    )
    assert response.status_code == 400
    assert "大写字母" in response.get_data(as_text=True)
