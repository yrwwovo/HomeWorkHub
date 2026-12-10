"""时间、格式化等通用小工具。"""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

LOCAL_TZ = ZoneInfo("Asia/Shanghai")


def utcnow() -> datetime:
    """统一存储的 naive UTC 时间。"""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def to_local(dt: datetime | None) -> datetime | None:
    """UTC（naive）-> 本地时区（naive），用于展示。"""
    if dt is None:
        return None
    return dt.replace(tzinfo=timezone.utc).astimezone(LOCAL_TZ).replace(tzinfo=None)


def to_utc(dt: datetime | None) -> datetime | None:
    """本地时区（naive）-> UTC（naive），用于入库。"""
    if dt is None:
        return None
    return dt.replace(tzinfo=LOCAL_TZ).astimezone(timezone.utc).replace(tzinfo=None)


def now_local() -> datetime:
    """本地时区（naive），仅用于生成日期字符串，不用于入库。"""
    return datetime.now(LOCAL_TZ).replace(tzinfo=None)


def parse_local_datetime(value: str) -> datetime | None:
    """解析 <input type=datetime-local> 的值（本地时间）。

    空值返回 None；格式非法抛 ValueError，由调用方转成表单错误，
    避免“非法日期悄悄变成 None（永不到期）”。
    """
    if not value:
        return None
    value = value.strip().replace("T", " ")
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue
    raise ValueError("日期时间格式不正确，请使用 YYYY-MM-DD HH:MM")


def fmt_local(dt: datetime | None, fmt: str = "%Y-%m-%d %H:%M") -> str:
    local = to_local(dt)
    return local.strftime(fmt) if local else "—"


def human_size(num: int | None) -> str:
    if not num:
        return "0 B"
    units = ["B", "KB", "MB", "GB"]
    size = float(num)
    for unit in units:
        if size < 1024 or unit == units[-1]:
            return f"{size:.0f} {unit}" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1024
    return f"{num} B"
