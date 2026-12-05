"""应用配置：开发 / 测试 / 生产共用一套，通过环境变量覆盖。"""
import os
from datetime import timedelta


def _env_int(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, default))
    except (TypeError, ValueError):
        return default


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-please-change-in-production")
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL", "sqlite:///app.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}

    # 上传与请求体
    MAX_CONTENT_LENGTH = _env_int("MAX_CONTENT_LENGTH_MB", 25) * 1024 * 1024
    UPLOAD_ROOT = os.environ.get("UPLOAD_ROOT")  # 空则用 instance/uploads
    TRASH_ROOT = os.environ.get("TRASH_ROOT")    # 空则用 instance/trash

    # 会话
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.environ.get("SESSION_COOKIE_SECURE", "0") == "1"
    PERMANENT_SESSION_LIFETIME = timedelta(hours=_env_int("SESSION_LIFETIME_HOURS", 8))

    # CSRF：表单长期有效，避免学生开着页面过期
    WTF_CSRF_TIME_LIMIT = None

    # 业务默认值
    DEFAULT_MAX_SIZE_MB = 20
    DEFAULT_NAMING_TEMPLATE = "{class}_{student_no}_{name}_{assignment}"
    LOGIN_MAX_FAILURES = _env_int("LOGIN_MAX_FAILURES", 5)
    LOGIN_LOCK_MINUTES = _env_int("LOGIN_LOCK_MINUTES", 15)

    # 演示/初始化管理员
    ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "admin")
    ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "Admin@2026")

    TESTING = False
    DEBUG = False


class TestConfig(Config):
    TESTING = True
    SECRET_KEY = "test-secret"
    WTF_CSRF_ENABLED = False
    SQLALCHEMY_DATABASE_URI = "sqlite://"
    LOGIN_MAX_FAILURES = 3
