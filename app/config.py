"""应用配置：开发 / 测试 / 生产共用一套，通过环境变量覆盖。"""
import os
from datetime import timedelta


def _env_int(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, default))
    except (TypeError, ValueError):
        return default


def _env_bool(name: str, default: bool) -> bool:
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


class Config:
    PRODUCTION = os.getenv("HUB_ENV") == "production"
    REQUIRE_ACTIVATION = _env_bool("REQUIRE_ACTIVATION", False)
    MIN_FREE_MB = _env_int("MIN_FREE_MB", 512)
    CLASS_QUOTA_MB = _env_int("CLASS_QUOTA_MB", 10240)
    BACKUP_ROOT = os.getenv("BACKUP_ROOT")
    PUBLIC_HOST = os.getenv("PUBLIC_HOST", "")

    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-please-change-in-production")
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL", "sqlite:///app.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}

    # SQLite：WAL + busy_timeout，读写并发时避免直接 database is locked。
    SQLITE_TUNING = _env_bool("SQLITE_TUNING", True)
    SQLITE_WAL = _env_bool("SQLITE_WAL", True)
    SQLITE_BUSY_TIMEOUT_MS = _env_int("SQLITE_BUSY_TIMEOUT_MS", 5000)
    SQLITE_SYNCHRONOUS = os.environ.get("SQLITE_SYNCHRONOUS", "NORMAL")

    # 上传与请求体：单文件上限 × 文件数 + multipart 开销，必须显式推导，
    # 不能只按“单个作业最大文件”设置，否则多文件作业必然先被 413 拦下。
    MAX_FILES_CEILING = 5
    MAX_SIZE_CEILING_MB = 25
    MAX_CONTENT_OVERHEAD_MB = 2
    MAX_CONTENT_LENGTH = (
        _env_int("MAX_CONTENT_LENGTH_MB", MAX_SIZE_CEILING_MB * MAX_FILES_CEILING + MAX_CONTENT_OVERHEAD_MB)
        * 1024
        * 1024
    )
    UPLOAD_ROOT = os.environ.get("UPLOAD_ROOT")  # 空则用 instance/uploads
    TMP_ROOT = os.environ.get("TMP_ROOT")
    TRASH_ROOT = os.environ.get("TRASH_ROOT")    # 空则用 instance/trash

    # 反向代理白名单：只有来自这些地址的请求才读取 X-Forwarded-For。
    TRUSTED_PROXIES = tuple(
        p.strip() for p in os.environ.get("TRUSTED_PROXIES", "").split(",") if p.strip()
    )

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
    # 可在浏览器内直接核对的文件类型（与 services/storage.py 的白名单保持一致）
    PREVIEW_EXTS = ("pdf", "png", "jpg", "jpeg", "gif", "txt", "md", "csv")
    LOGIN_MAX_FAILURES = _env_int("LOGIN_MAX_FAILURES", 5)
    LOGIN_LOCK_MINUTES = _env_int("LOGIN_LOCK_MINUTES", 15)
    # 同一来源 IP 的全局失败闸门，防止换用户名撞库。
    LOGIN_IP_MAX_FAILURES = _env_int("LOGIN_IP_MAX_FAILURES", 30)
    LOGIN_IP_WINDOW_MINUTES = _env_int("LOGIN_IP_WINDOW_MINUTES", 5)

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
    LOGIN_IP_MAX_FAILURES = 20
    TRUSTED_PROXIES = ()
