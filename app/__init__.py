"""应用工厂：扩展初始化、蓝图注册、错误处理、模板过滤器、CLI。"""
import logging
import os
from pathlib import Path

from flask import Flask, render_template, request, session
from flask_login import current_user, logout_user
from sqlalchemy import event

from .config import Config
from .extensions import csrf, db, login_manager
from .utils import fmt_local, human_size, parse_local_datetime, to_local, to_utc, utcnow


def create_app(config_object=None, **overrides) -> Flask:
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(Config)
    if config_object is not None:
        if isinstance(config_object, dict):
            app.config.update(config_object)
        else:
            app.config.from_object(config_object)
    if overrides:
        app.config.update(overrides)

    _validate_config(app)
    _prepare_directories(app)
    _init_extensions(app)
    _configure_sqlite(app)
    _register_blueprints(app)
    _register_hooks(app)
    _register_template_helpers(app)
    _register_error_handlers(app)

    from .cli import register_cli

    register_cli(app)
    return app


def _validate_config(app: Flask) -> None:
    """启动即失败，不把配置错误留到第一个多文件作业上传时才暴露。"""
    ceiling = (
        int(app.config["MAX_FILES_CEILING"]) * int(app.config["MAX_SIZE_CEILING_MB"])
        + int(app.config["MAX_CONTENT_OVERHEAD_MB"])
    ) * 1024 * 1024
    if int(app.config["MAX_CONTENT_LENGTH"]) < ceiling:
        actual = int(app.config["MAX_CONTENT_LENGTH"]) / (1024 * 1024)
        raise RuntimeError(
            "MAX_CONTENT_LENGTH 配置过小："
            f"当前 {actual:.1f} MB，但单文件上限 {app.config['MAX_SIZE_CEILING_MB']} MB × "
            f"最多 {app.config['MAX_FILES_CEILING']} 个文件至少需要 {ceiling // (1024 * 1024)} MB。"
        )


def _configure_sqlite(app: Flask) -> None:
    """给文件型 SQLite 打开 WAL 与 busy_timeout；内存库跳过。"""
    if not app.config.get("SQLITE_TUNING"):
        return
    uri = str(app.config.get("SQLALCHEMY_DATABASE_URI") or "")
    if not uri.startswith("sqlite") or uri in {"sqlite://", "sqlite:///:memory:"}:
        return
    sync = str(app.config.get("SQLITE_SYNCHRONOUS", "NORMAL")).upper()
    if sync not in {"OFF", "NORMAL", "FULL", "EXTRA"}:
        sync = "NORMAL"
    timeout_ms = int(app.config.get("SQLITE_BUSY_TIMEOUT_MS", 5000))

    with app.app_context():
        engine = db.engine

        @event.listens_for(engine, "connect")
        def _set_sqlite_pragmas(dbapi_connection, _connection_record):
            cursor = dbapi_connection.cursor()
            try:
                if app.config.get("SQLITE_WAL"):
                    cursor.execute("PRAGMA journal_mode=WAL")
                cursor.execute(f"PRAGMA busy_timeout={timeout_ms}")
                cursor.execute(f"PRAGMA synchronous={sync}")
            finally:
                cursor.close()


def _prepare_directories(app: Flask) -> None:
    instance = Path(app.instance_path)
    defaults = {
        "UPLOAD_ROOT": str(instance / "uploads"),
        "TRASH_ROOT": str(instance / "trash"),
        "TMP_ROOT": str(instance / "tmp"),
        "LOG_ROOT": str(instance / "logs"),
    }
    for key, default in defaults.items():
        if not app.config.get(key):
            app.config[key] = default
        Path(app.config[key]).mkdir(parents=True, exist_ok=True)


def _init_extensions(app: Flask) -> None:
    db.init_app(app)
    csrf.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message = "请先登录后再访问该页面。"
    login_manager.login_message_category = "warning"

    from .models import User

    @login_manager.user_loader
    def load_user(user_id: str):
        try:
            user = db.session.get(User, int(user_id))
        except (TypeError, ValueError):
            return None
        return user if user and user.is_active else None


def _register_blueprints(app: Flask) -> None:
    from .admin.routes import admin_bp
    from .auth.routes import auth_bp
    from .student.routes import student_bp
    from .teacher.routes import teacher_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(teacher_bp, url_prefix="/teacher")
    app.register_blueprint(student_bp, url_prefix="/student")
    app.register_blueprint(admin_bp, url_prefix="/admin")


def _register_hooks(app: Flask) -> None:
    @app.before_request
    def _check_auth_version():
        """改密/重置后让旧会话立即失效。"""
        if not current_user.is_authenticated:
            return None
        if session.get("auth_version") != current_user.auth_version:
            logout_user()
            session.clear()
            from flask import flash, redirect, url_for

            flash("登录状态已失效，请重新登录。", "warning")
            return redirect(url_for("auth.login"))
        return None

    @app.before_request
    def _force_password_change():
        """首次登录（临时密码）必须先改密，才能使用其他功能。"""
        if not current_user.is_authenticated or not current_user.must_change_password:
            return None
        endpoint = request.endpoint or ""
        if endpoint.startswith("static") or endpoint in {
            "auth.change_password",
            "auth.logout",
            "auth.login",
        }:
            return None
        from flask import flash, redirect, url_for

        flash("首次登录需先修改密码。", "warning")
        return redirect(url_for("auth.change_password"))

    @app.after_request
    def _security_headers(resp):
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        resp.headers.setdefault("Referrer-Policy", "same-origin")
        return resp

    @app.context_processor
    def _inject_globals():
        return {
            "now": utcnow(),
            "current_year": utcnow().year,
        }


def _register_template_helpers(app: Flask) -> None:
    app.jinja_env.filters["localtime"] = fmt_local
    app.jinja_env.filters["filesize"] = human_size
    app.jinja_env.filters["to_local"] = to_local
    app.jinja_env.globals["parse_local_datetime"] = parse_local_datetime
    app.jinja_env.globals["to_utc"] = to_utc


def _register_error_handlers(app: Flask) -> None:
    def _render(code: int, title: str, message: str):
        return render_template(f"errors/{code}.html", code=code, title=title, message=message), code

    @app.errorhandler(403)
    def forbidden(_e):
        return _render(403, "没有权限", "当前账号无权访问该资源。")

    @app.errorhandler(404)
    def not_found(_e):
        return _render(404, "页面不存在", "你访问的页面不存在，或资源已被移除。")

    @app.errorhandler(413)
    def too_large(_e):
        limit_mb = app.config["MAX_CONTENT_LENGTH"] // (1024 * 1024)
        size_mb = app.config["MAX_SIZE_CEILING_MB"]
        files = app.config["MAX_FILES_CEILING"]
        return _render(
            413,
            "文件太大",
            f"本次上传总大小超过服务器上限（{limit_mb} MB）。"
            f"单文件上限 {size_mb} MB、一次最多 {files} 个文件；"
            "请减少文件数量，或压缩后分次提交。",
        )

    @app.errorhandler(500)
    def server_error(e):
        db.session.rollback()
        app.logger.exception("未处理异常: %s", e)
        return _render(500, "服务器开小差了", "操作没有完成，请稍后重试；若持续出现请联系管理员。")
