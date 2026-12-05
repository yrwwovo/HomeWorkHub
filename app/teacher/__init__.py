"""教师蓝图。"""
from flask import Blueprint

teacher_bp = Blueprint("teacher", __name__)

from . import routes  # noqa: E402,F401
