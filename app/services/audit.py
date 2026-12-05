"""审计日志：统一入口，只追加。"""
import json
from datetime import datetime, timedelta

from flask import has_request_context, request
from flask_login import current_user

from ..extensions import db
from ..models import AuditLog
from ..utils import utcnow

ACTION_LABELS = {
    "LOGIN_SUCCESS": "登录成功",
    "LOGIN_FAILED": "登录失败",
    "LOGOUT": "退出登录",
    "FIRST_LOGIN_SET_PASSWORD": "首次激活设密",
    "CHANGE_PASSWORD": "修改密码",
    "PASSWORD_RESET": "重置学生密码",
    "CLASS_CREATE": "创建班级",
    "CLASS_UPDATE": "编辑班级",
    "STUDENT_IMPORT": "导入学生",
    "ASSIGNMENT_CREATE": "创建作业",
    "ASSIGNMENT_UPDATE": "编辑作业",
    "ASSIGNMENT_STATUS": "变更作业状态",
    "SUBMISSION_CREATE": "提交作业",
    "SUBMISSION_WITHDRAW": "撤回提交",
    "FILE_DOWNLOAD": "下载文件",
    "DOWNLOAD_BATCH": "批量下载",
    "EXPORT_SUBMISSIONS": "导出提交记录",
    "EXPORT_MISSING": "导出未提交名单",
    "TEACHER_CREATE": "创建教师账号",
    "TEACHER_TOGGLE": "启用/停用教师",
    "BACKUP": "备份数据",
}


def action_label(action: str) -> str:
    return ACTION_LABELS.get(action, action)


def log_action(
    action: str,
    target_type: str | None = None,
    target_id=None,
    detail: dict | None = None,
    actor=None,
) -> AuditLog:
    """写一条审计记录；不提交事务，由调用方统一 commit。"""
    ip = None
    ua = None
    if has_request_context():
        ip = request.headers.get("X-Forwarded-For", request.remote_addr)
        ua = (request.user_agent.string or "")[:255] if request.user_agent else None
        if ip and "," in ip:
            ip = ip.split(",")[0].strip()

    if actor is None:
        try:
            actor = current_user if current_user.is_authenticated else None
        except Exception:
            actor = None

    entry = AuditLog(
        actor_user_id=actor.id if actor is not None and getattr(actor, "id", None) else None,
        actor_role=actor.role if actor is not None else None,
        action=action,
        target_type=target_type,
        target_id=str(target_id) if target_id is not None else None,
        detail_json=json.dumps(detail, ensure_ascii=False, default=str) if detail else None,
        ip=ip[:64] if ip else None,
        user_agent=ua,
        created_at=utcnow(),
    )
    db.session.add(entry)
    return entry


def cleanup_old(days: int = 365) -> int:
    """P1：清理超期日志（默认不自动调用）。"""
    cutoff = utcnow() - timedelta(days=days)
    deleted = AuditLog.query.filter(AuditLog.created_at < cutoff).delete()
    db.session.commit()
    return deleted
