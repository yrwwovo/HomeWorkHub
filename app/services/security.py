"""密码策略与登录限流。"""
import re
import secrets
import string
import time

from flask import current_app

_UPPER = re.compile(r"[A-Z]")
_LOWER = re.compile(r"[a-z]")
_DIGIT = re.compile(r"[0-9]")
_WHITESPACE = re.compile(r"\s")

# 进程内失败计数：单机课程项目足够；多进程部署时可换 Redis/数据库
_failures: dict[str, list[float]] = {}
_ip_failures: dict[str, list[float]] = {}


def validate_password(password: str, student_no: str | None = None, name: str | None = None) -> list[str]:
    """返回不符合的规则列表；空列表代表通过。"""
    errors: list[str] = []
    password = password or ""
    if not 8 <= len(password) <= 20:
        errors.append("长度需为 8–20 位")
    if not _UPPER.search(password):
        errors.append("至少包含一个大写字母")
    if not _LOWER.search(password):
        errors.append("至少包含一个小写字母")
    if not _DIGIT.search(password):
        errors.append("至少包含一个数字")
    if _WHITESPACE.search(password):
        errors.append("不能包含空格")
    if student_no and password == student_no:
        errors.append("密码不能与学号相同")
    if name and password == name:
        errors.append("密码不能与姓名相同")
    return errors


def generate_temp_password(length: int = 10) -> str:
    """临时密码：大小写字母 + 数字，排除易混淆字符 0O1lI。"""
    alphabet = "".join(
        ch for ch in (string.ascii_letters + string.digits) if ch not in "0O1lI"
    )
    while True:
        pwd = "".join(secrets.choice(alphabet) for _ in range(length))
        if _UPPER.search(pwd) and _LOWER.search(pwd) and _DIGIT.search(pwd):
            return pwd


def throttle_key(username: str, ip: str | None) -> str:
    return f"{(username or '').strip().lower()}|{ip or '-'}"


def _max_failures() -> int:
    return int(current_app.config.get("LOGIN_MAX_FAILURES", 5))


def _lock_seconds() -> int:
    return int(current_app.config.get("LOGIN_LOCK_MINUTES", 15)) * 60


def is_locked(key: str) -> bool:
    now = time.time()
    stamps = [t for t in _failures.get(key, []) if now - t < _lock_seconds()]
    _failures[key] = stamps
    return len(stamps) >= _max_failures()


def record_failure(key: str) -> None:
    now = time.time()
    stamps = [t for t in _failures.get(key, []) if now - t < _lock_seconds()]
    stamps.append(now)
    _failures[key] = stamps


def reset_failures(key: str) -> None:
    _failures.pop(key, None)


def ip_key(ip: str | None) -> str:
    return f"ip|{ip or '-'}"


def _ip_window_seconds() -> int:
    return int(current_app.config.get("LOGIN_IP_WINDOW_MINUTES", 5)) * 60


def _ip_max_failures() -> int:
    return int(current_app.config.get("LOGIN_IP_MAX_FAILURES", 30))


def is_ip_locked(ip: str | None) -> bool:
    """同一来源 IP 在窗口内的总失败数是否超限（换用户名也挡）。"""
    now = time.time()
    key = ip_key(ip)
    stamps = [t for t in _ip_failures.get(key, []) if now - t < _ip_window_seconds()]
    _ip_failures[key] = stamps
    return len(stamps) >= _ip_max_failures()


def record_ip_failure(ip: str | None) -> None:
    now = time.time()
    key = ip_key(ip)
    stamps = [t for t in _ip_failures.get(key, []) if now - t < _ip_window_seconds()]
    stamps.append(now)
    _ip_failures[key] = stamps


def clear_all() -> None:
    """测试用。"""
    _failures.clear()
    _ip_failures.clear()
