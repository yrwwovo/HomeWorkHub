"""管理端：用户、角色、停用、审计。"""
from app.extensions import db
from app.models import AuditLog, User

from .conftest import login, make_user


def test_admin_dashboard_requires_admin(client, teacher):
    login(client, "t001", "Teacher@2026")
    assert client.get("/admin/").status_code == 403


def test_admin_dashboard_renders(client, admin):
    login(client, "admin", "Admin@2026")
    response = client.get("/admin/")
    assert response.status_code == 200
    assert "管理概览" in response.get_data(as_text=True)


def test_admin_user_list_filters(client, admin, teacher, student):
    login(client, "admin", "Admin@2026")
    response = client.get("/admin/users?role=teacher")
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "t001" in html
    assert "202301001" not in html


def test_admin_creates_teacher_with_temp_password(client, admin):
    login(client, "admin", "Admin@2026")
    response = client.post(
        "/admin/users/new",
        data={"username": "t009", "display_name": "赵老师", "role": "teacher"},
        follow_redirects=True,
    )
    assert response.status_code == 200
    user = User.query.filter_by(username="t009").first()
    assert user is not None
    assert user.must_change_password is True
    assert "初始密码" in response.get_data(as_text=True)


def test_admin_cannot_change_own_role(client, admin):
    login(client, "admin", "Admin@2026")
    response = client.post(f"/admin/users/{admin.id}/role", data={"role": "teacher"}, follow_redirects=True)
    assert response.status_code == 200
    db.session.refresh(admin)
    assert admin.role == "admin"


def test_admin_cannot_demote_teacher_with_classes(client, admin, teacher, course_class):
    login(client, "admin", "Admin@2026")
    response = client.post(
        f"/admin/users/{teacher.id}/role", data={"role": "student"}, follow_redirects=True
    )
    assert response.status_code == 200
    db.session.refresh(teacher)
    assert teacher.role == "teacher"


def test_admin_toggle_disables_login(client, admin, teacher):
    login(client, "admin", "Admin@2026")
    client.post(f"/admin/users/{teacher.id}/toggle", follow_redirects=True)
    db.session.refresh(teacher)
    assert teacher.is_active is False
    client.post("/logout")
    response = login(client, "t001", "Teacher@2026")
    assert response.status_code == 403


def test_admin_audit_log_lists_actions(client, admin):
    login(client, "admin", "Admin@2026")
    assert AuditLog.query.filter_by(action="LOGIN_SUCCESS").count() >= 1
    response = client.get("/admin/audit?q=admin")
    assert response.status_code == 200
    assert "登录成功" in response.get_data(as_text=True)


def test_admin_reset_password_forces_change(client, admin, teacher):
    login(client, "admin", "Admin@2026")
    response = client.post(f"/admin/users/{teacher.id}/reset-password", follow_redirects=True)
    assert response.status_code == 200
    db.session.refresh(teacher)
    assert teacher.must_change_password is True
    assert "临时密码" in response.get_data(as_text=True)
