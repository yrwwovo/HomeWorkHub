"""管理员端：用户与角色管理、班级查询、审计日志。"""
import json
import re
from datetime import datetime

from flask import abort, flash, redirect, render_template, request, url_for
from flask_login import current_user
from sqlalchemy import func, or_

from ..extensions import db
from ..guards import admin_required
from ..models import (
    ROLE_ADMIN,
    ROLE_STUDENT,
    ROLE_TEACHER,
    AuditLog,
    CourseClass,
    Submission,
    User,
)
from ..services import audit, security
from ..utils import fmt_local, utcnow
from . import admin_bp

ROLE_LABELS = {ROLE_STUDENT: "学生", ROLE_TEACHER: "教师", ROLE_ADMIN: "管理员"}
USERNAME_RE = re.compile(r"^[A-Za-z0-9_-]{3,32}$")


@admin_bp.route("/")
@admin_required
def dashboard():
    counts = {
        "teachers": User.query.filter_by(role=ROLE_TEACHER).count(),
        "students": User.query.filter_by(role=ROLE_STUDENT).count(),
        "classes": CourseClass.query.count(),
        "submissions": Submission.query.filter_by(status="submitted").count(),
    }
    recent = AuditLog.query.order_by(AuditLog.created_at.desc()).limit(12).all()
    return render_template(
        "admin/dashboard.html",
        counts=counts,
        recent=[{"log": log, "detail": _detail(log)} for log in recent],
        role_labels=ROLE_LABELS,
    )


def _detail(log: AuditLog) -> dict:
    if not log.detail_json:
        return {}
    try:
        value = json.loads(log.detail_json)
        return value if isinstance(value, dict) else {"value": value}
    except (ValueError, TypeError):
        return {}


@admin_bp.route("/users")
@admin_required
def users():
    q = (request.args.get("q") or "").strip()
    role = request.args.get("role") or ""
    page = max(request.args.get("page", type=int) or 1, 1)
    per_page = 20
    query = User.query
    if q:
        like = f"%{q}%"
        query = query.filter(or_(User.username.like(like), User.display_name.like(like)))
    if role in ROLE_LABELS:
        query = query.filter_by(role=role)
    pagination = query.order_by(User.role, User.username).paginate(
        page=page, per_page=per_page, error_out=False
    )
    return render_template(
        "admin/users.html",
        pagination=pagination,
        q=q,
        role=role,
        role_labels=ROLE_LABELS,
        now=utcnow(),
    )


@admin_bp.route("/users/new", methods=["GET", "POST"])
@admin_required
def user_new():
    values = {"username": "", "display_name": "", "role": ROLE_TEACHER}
    if request.method == "POST":
        values = {
            "username": (request.form.get("username") or "").strip(),
            "display_name": (request.form.get("display_name") or "").strip(),
            "role": request.form.get("role") or ROLE_TEACHER,
        }
        errors = []
        if not USERNAME_RE.match(values["username"]):
            errors.append("账号需为 3–32 位字母、数字、下划线或连字符。")
        if not values["display_name"] or len(values["display_name"]) > 50:
            errors.append("姓名/工号显示名必填，且不超过 50 字。")
        if values["role"] not in ROLE_LABELS:
            errors.append("角色无效。")
        if User.query.filter_by(username=values["username"]).first():
            errors.append("该账号已存在。")
        if errors:
            for message in errors:
                flash(message, "danger")
            return render_template("admin/user_form.html", values=values, role_labels=ROLE_LABELS)

        user = User(
            username=values["username"],
            display_name=values["display_name"],
            role=values["role"],
            must_change_password=True,
        )
        db.session.add(user)
        db.session.flush()
        password = security.generate_temp_password(10)
        user.set_password(password)
        audit.log_action(
            "USER_CREATE",
            target_type="user",
            target_id=user.id,
            detail={"username": user.username, "role": user.role},
        )
        db.session.commit()
        flash(
            f"账号 {user.username} 已创建，初始密码：{password}（仅显示一次，请转交本人后提醒其首次登录修改）。",
            "success",
        )
        return redirect(url_for("admin.users"))

    return render_template("admin/user_form.html", values=values, role_labels=ROLE_LABELS)


@admin_bp.route("/users/<int:user_id>/role", methods=["POST"])
@admin_required
def user_role(user_id: int):
    user = db.session.get(User, user_id)
    if user is None:
        abort(404)
    role = request.form.get("role") or ""
    if role not in ROLE_LABELS:
        flash("角色无效。", "danger")
        return redirect(url_for("admin.users"))
    if user.id == current_user.id:
        flash("不能修改自己的角色。", "danger")
        return redirect(url_for("admin.users"))
    if user.role == ROLE_TEACHER and role != ROLE_TEACHER and user.classes.count():
        flash("该教师名下仍有班级，请先移交或归档班级后再变更角色。", "danger")
        return redirect(url_for("admin.users", q=user.username))
    if user.role == role:
        flash("角色未变化。", "info")
        return redirect(url_for("admin.users", q=user.username))
    old = user.role
    user.role = role
    audit.log_action(
        "USER_ROLE_CHANGE",
        target_type="user",
        target_id=user.id,
        detail={"username": user.username, "from": old, "to": role},
    )
    db.session.commit()
    flash(f"{user.display_name} 的角色已从「{ROLE_LABELS[old]}」改为「{ROLE_LABELS[role]}」。", "success")
    return redirect(url_for("admin.users", q=user.username))


@admin_bp.route("/users/<int:user_id>/toggle", methods=["POST"])
@admin_required
def user_toggle(user_id: int):
    user = db.session.get(User, user_id)
    if user is None:
        abort(404)
    if user.id == current_user.id:
        flash("不能停用自己。", "danger")
        return redirect(url_for("admin.users"))
    user.is_active = not user.is_active
    user.auth_version += 1
    audit.log_action(
        "USER_TOGGLE",
        target_type="user",
        target_id=user.id,
        detail={"username": user.username, "active": user.is_active},
    )
    db.session.commit()
    flash(f"{user.display_name} 已{'启用' if user.is_active else '停用'}。", "success")
    return redirect(url_for("admin.users", q=user.username))


@admin_bp.route("/users/<int:user_id>/reset-password", methods=["POST"])
@admin_required
def reset_password(user_id: int):
    user = db.session.get(User, user_id)
    if user is None:
        abort(404)
    if user.id == current_user.id and user.role == ROLE_ADMIN:
        flash("请使用「修改密码」功能修改自己的密码。", "danger")
        return redirect(url_for("admin.users"))
    password = security.generate_temp_password(10)
    user.set_password(password)
    user.must_change_password = True
    user.auth_version += 1
    audit.log_action(
        "PASSWORD_RESET",
        target_type="user",
        target_id=user.id,
        detail={"username": user.username, "by": "admin"},
    )
    db.session.commit()
    flash(
        f"已为 {user.username} 生成临时密码：{password}（仅显示一次，对方登录后必须立即修改）。",
        "success",
    )
    return redirect(url_for("admin.users", q=user.username))


@admin_bp.route("/classes")
@admin_required
def classes():
    q = (request.args.get("q") or "").strip()
    query = CourseClass.query
    if q:
        like = f"%{q}%"
        query = query.filter(or_(CourseClass.name.like(like), CourseClass.code.like(like)))
    rows = query.order_by(CourseClass.created_at.desc()).all()
    return render_template("admin/classes.html", rows=rows, q=q)


def _parse_date(value: str):
    if not value:
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d")
    except ValueError:
        return None


@admin_bp.route("/audit")
@admin_required
def audit_logs():
    q = (request.args.get("q") or "").strip()
    action = (request.args.get("action") or "").strip()
    date_from = request.args.get("from") or ""
    date_to = request.args.get("to") or ""
    page = max(request.args.get("page", type=int) or 1, 1)
    per_page = 30

    query = AuditLog.query.outerjoin(User, AuditLog.actor_user_id == User.id)
    if q:
        like = f"%{q}%"
        query = query.filter(
            or_(User.username.like(like), User.display_name.like(like), AuditLog.target_id.like(like))
        )
    if action:
        query = query.filter(AuditLog.action == action)
    start = _parse_date(date_from)
    end = _parse_date(date_to)
    if start:
        query = query.filter(AuditLog.created_at >= start)
    if end:
        query = query.filter(AuditLog.created_at < end.replace(hour=23, minute=59, second=59))

    pagination = query.order_by(AuditLog.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    actions = [
        row[0]
        for row in db.session.query(AuditLog.action)
        .group_by(AuditLog.action)
        .order_by(func.count(AuditLog.id).desc())
        .all()
    ]
    return render_template(
        "admin/audit.html",
        pagination=pagination,
        rows=[{"log": log, "detail": _detail(log)} for log in pagination.items],
        q=q,
        action=action,
        date_from=date_from,
        date_to=date_to,
        actions=actions,
        action_label=audit.action_label,
        role_labels=ROLE_LABELS,
    )
