"""教师端公共查询与权限守卫。"""
from flask import abort
from flask_login import current_user
from sqlalchemy import func

from ..extensions import db
from ..models import (
    ASSIGNMENT_PUBLISHED,
    SUBMISSION_SUBMITTED,
    Assignment,
    CourseClass,
    Enrollment,
    Student,
    Submission,
)


def owned_class_or_404(class_id: int) -> CourseClass:
    course_class = db.session.get(CourseClass, class_id)
    if course_class is None or course_class.teacher_id != current_user.id:
        abort(404)
    return course_class


def owned_assignment_or_404(assignment_id: int) -> Assignment:
    assignment = db.session.get(Assignment, assignment_id)
    if assignment is None or assignment.course_class.teacher_id != current_user.id:
        abort(404)
    return assignment


def students_of(course_class: CourseClass) -> list[Student]:
    return (
        Student.query.join(Enrollment, Enrollment.student_id == Student.id)
        .filter(Enrollment.class_id == course_class.id)
        .order_by(Student.student_no)
        .all()
    )


def effective_submissions(assignment: Assignment) -> dict[int, Submission]:
    """每个学生的最新有效提交（status=submitted 的最大 version）。"""
    rows = (
        Submission.query.filter_by(
            assignment_id=assignment.id, status=SUBMISSION_SUBMITTED
        )
        .order_by(Submission.student_id, Submission.version.desc())
        .all()
    )
    latest: dict[int, Submission] = {}
    for submission in rows:
        latest.setdefault(submission.student_id, submission)
    return latest


def progress_for(assignment: Assignment, students: list[Student] | None = None) -> dict:
    """提交进度 + 未交名单，供班级详情/作业列表复用。"""
    students = list(students) if students is not None else students_of(assignment.course_class)
    latest = effective_submissions(assignment)
    missing = [s for s in students if s.id not in latest]
    late = sum(1 for s in latest.values() if s.is_late)
    total = len(students)
    return {
        "total": total,
        "submitted": len(latest),
        "missing": len(missing),
        "late": late,
        "rate": round(len(latest) * 100 / total) if total else 0,
        "missing_students": missing,
    }


def stats_for(assignment: Assignment) -> dict:
    progress = progress_for(assignment)
    progress.pop("missing_students", None)
    return progress


def open_assignments_for(teacher_id: int) -> list[Assignment]:
    return (
        Assignment.query.join(CourseClass)
        .filter(CourseClass.teacher_id == teacher_id, Assignment.status == ASSIGNMENT_PUBLISHED)
        .order_by(Assignment.deadline.is_(None), Assignment.deadline)
        .all()
    )


def distinct_student_count(teacher_id: int) -> int:
    return (
        db.session.query(func.count(func.distinct(Enrollment.student_id)))
        .join(CourseClass, CourseClass.id == Enrollment.class_id)
        .filter(CourseClass.teacher_id == teacher_id)
        .scalar()
        or 0
    )
