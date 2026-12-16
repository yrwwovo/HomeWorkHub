"""登录、登出、改密。"""
from flask import current_app
from ..services.operations import serialized
from flask import flash, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required, login_user, logout_user

from ..extensions import db
from ..models import User
from ..services import audit, security
from ..services.network import get_client_ip
from ..utils import utcnow
from . import auth_bp

HOME_ENDPOINTS = {
    "teacher": "teacher.dashboard",
    "student": "student.dashboard",
    "admin": "admin.dashboard",
}


def home_url(user=None) -> str:
    user = user or current_user
    return url_for(HOME_ENDPOINTS.get(user.role, "auth.login"))


def _safe_next(target: str | None) -> str | None:
    if target and target.startswith("/") and not target.startswith("//"):
        return target
    return None


def _record_login_failure(username: str, reason: str) -> None:
    audit.log_action(
        "LOGIN_FAILED",
        target_type="user",
        target_id=username,
        detail={"username": username, "reason": reason},
    )
    db.session.commit()


@auth_bp.route("/")
def index():
    if not current_user.is_authenticated:
        return redirect(url_for("auth.login"))
    return redirect(home_url())


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(home_url())

    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""
        remember = request.form.get("remember") == "on"
        ip = get_client_ip()
        key = security.throttle_key(username, ip)

        if security.is_ip_locked(ip):
            flash("该来源尝试次数过多，请稍后再试。", "danger")
            return render_template("auth/login.html", username=username), 429
        if security.is_locked(key):
            flash("尝试次数过多，请等待 15 分钟后再试。", "danger")
            return render_template("auth/login.html", username=username), 429

        if not username or not password:
            flash("请输入用户名和密码。", "warning")
            return render_template("auth/login.html", username=username), 400

        user = User.query.filter_by(username=username).first()
        if user is None or not user.has_password() or not user.check_password(password):
            security.record_failure(key)
            security.record_ip_failure(ip)
            _record_login_failure(username, "user_not_found" if user is None else "bad_password")
            flash("用户名或密码错误。", "danger")
            return render_template("auth/login.html", username=username), 401

        if not user.is_active:
            _record_login_failure(username, "inactive")
            flash("该账号已被停用，请联系管理员。", "danger")
            return render_template("auth/login.html", username=username), 403

        security.reset_failures(key)
        login_user(user, remember=remember)
        session.permanent = True
        session["auth_version"] = user.auth_version
        user.last_login_at = utcnow()
        audit.log_action("LOGIN_SUCCESS", target_type="user", target_id=user.id)
        db.session.commit()

        if user.must_change_password:
            flash("首次登录请先设置新密码。", "warning")
            return redirect(url_for("auth.change_password"))

        next_url = _safe_next(request.args.get("next"))
        flash(f"欢迎回来，{user.display_name}。", "success")
        return redirect(next_url or home_url(user))

    return render_template("auth/login.html", username="")


@auth_bp.route("/logout", methods=["POST"])
def logout():
    if current_user.is_authenticated:
        audit.log_action("LOGOUT", target_type="user", target_id=current_user.id)
        db.session.commit()
        logout_user()
    session.clear()
    flash("已退出登录。", "info")
    return redirect(url_for("auth.login"))


@auth_bp.route("/activate", methods=["GET", "POST"])
@serialized
def activate():
    """学生首次使用：账号由教师导入、尚无密码，用学号+姓名核验后自行设置密码。"""
    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        name = (request.form.get("name") or "").strip()
        password = request.form.get("password") or ""
        confirm = request.form.get("confirm_password") or ""
        ip = get_client_ip()
        key = security.throttle_key(f"activate:{username}", ip)
        if security.is_ip_locked(ip):
            flash("该来源尝试次数过多，请稍后再试。", "danger")
            return render_template("auth/activate.html", username=username, name=name), 429
        if security.is_locked(key):
            flash("尝试次数过多，请等待 15 分钟后再试。", "danger")
            return render_template("auth/activate.html", username=username, name=name), 429

        errors: list[str] = []
        user = User.query.filter_by(username=username).first()
        student = user.student if user else None
        if user is None or user.role != "student" or student is None or student.name != name:
            security.record_failure(key)
            security.record_ip_failure(ip)
            flash("学号与姓名不匹配，或该账号不存在。", "danger")
            return render_template("auth/activate.html", username=username, name=name), 400
        if user.has_password():
            flash("该账号已设置密码，请直接登录；忘记密码请联系教师重置。", "info")
            return redirect(url_for("auth.login"))
        if current_app.config["REQUIRE_ACTIVATION"]:
            from itsdangerous import URLSafeTimedSerializer, BadData
            serializer = URLSafeTimedSerializer(current_app.secret_key, salt="student-activation-v1")
            try:
                valid = serializer.loads(request.form.get("activation_code", "").strip(),
                                         max_age=86400) == [user.id, user.auth_version]
            except BadData:
                valid = False
            if not valid or not user.is_active:
                security.record_failure(key)
                security.record_ip_failure(ip)
                flash("激活码无效或已过期，请联系任课教师。", "danger")
                return render_template("auth/activate.html", username=username, name=name), 400
        if password != confirm:
            errors.append("两次输入的密码不一致")
        errors.extend(security.validate_password(password, student_no=student.student_no, name=name))
        if errors:
            for message in errors:
                flash(message, "danger")
            return render_template("auth/activate.html", username=username, name=name), 400

        user.set_password(password)
        user.must_change_password = False
        user.auth_version += 1
        audit.log_action(
            "FIRST_LOGIN_SET_PASSWORD",
            target_type="user",
            target_id=user.id,
            detail={"username": user.username, "self_service": True},
        )
        db.session.commit()
        security.reset_failures(key)
        flash("初始密码已设置，请使用学号和新密码登录。", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/activate.html", username="", name="")


@auth_bp.route("/change-password", methods=["GET", "POST"])
@login_required
def change_password():
    forced = current_user.must_change_password
    if request.method == "POST":
        old_password = request.form.get("old_password") or ""
        new_password = request.form.get("new_password") or ""
        confirm = request.form.get("confirm_password") or ""

        errors: list[str] = []
        if not current_user.check_password(old_password):
            errors.append("当前密码不正确")
        if new_password != confirm:
            errors.append("两次输入的新密码不一致")
        if new_password and old_password and new_password == old_password:
            errors.append("新密码不能与当前密码相同")
        errors.extend(
            security.validate_password(
                new_password,
                student_no=current_user.student.student_no if current_user.student else None,
                name=current_user.display_name,
            )
        )
        if errors:
            for message in errors:
                flash(message, "danger")
            return render_template("auth/change_password.html", forced=forced), 400

        current_user.set_password(new_password)
        current_user.must_change_password = False
        current_user.auth_version += 1
        session["auth_version"] = current_user.auth_version
        audit.log_action(
            "FIRST_LOGIN_SET_PASSWORD" if forced else "CHANGE_PASSWORD",
            target_type="user",
            target_id=current_user.id,
        )
        db.session.commit()
        flash("密码已更新。", "success")
        return redirect(home_url())

    return render_template("auth/change_password.html", forced=forced)
