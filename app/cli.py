"""命令行工具：flask init-db / flask seed-demo / flask create-teacher。"""
from datetime import timedelta

import click
from flask import current_app
from flask.cli import with_appcontext
from sqlalchemy import text

from .extensions import db
from .models import (
    ASSIGNMENT_PUBLISHED,
    ROLE_ADMIN,
    ROLE_STUDENT,
    ROLE_TEACHER,
    Assignment,
    CourseClass,
    Enrollment,
    Student,
    Submission,
    SubmissionFile,
    User,
)
from .services import naming, storage
from .utils import utcnow


def register_cli(app) -> None:
    app.cli.add_command(init_db)
    app.cli.add_command(seed_demo)
    app.cli.add_command(create_teacher)
    app.cli.add_command(db_info)


@click.command("db-info")
@with_appcontext
def db_info() -> None:
    """打印 SQLite 实际生效的 journal_mode / busy_timeout / synchronous。"""
    mode = db.session.execute(text("PRAGMA journal_mode")).scalar()
    timeout = db.session.execute(text("PRAGMA busy_timeout")).scalar()
    sync = db.session.execute(text("PRAGMA synchronous")).scalar()
    click.echo(f"journal_mode={mode} busy_timeout={timeout} synchronous={sync}")


@click.command("init-db")
@click.option("--drop", is_flag=True, help="先删除所有表（危险，仅开发/演示使用）")
@with_appcontext
def init_db(drop: bool) -> None:
    """建表并确保管理员账号存在。"""
    if drop and current_app.config["PRODUCTION"]:
        raise click.ClickException("生产模式禁止删除表")
    if drop:
        click.confirm("这会删除数据库中的全部数据，确定继续？", abort=True)
        db.drop_all()
    db.create_all()
    _ensure_admin()
    db.session.commit()
    click.echo("数据库已初始化，管理员账号已就绪。")


def _ensure_admin() -> User:
    username = current_app.config["ADMIN_USERNAME"]
    admin = User.query.filter_by(username=username).first()
    if current_app.config["PRODUCTION"] and admin and admin.check_password("Admin@2026"):
        raise click.ClickException("已有管理员仍使用初始密码，请先在隔离环境改密")
    if admin is None:
        admin = User(
            username=username,
            display_name="系统管理员",
            role=ROLE_ADMIN,
            must_change_password=True,
        )
        admin.set_password(current_app.config["ADMIN_PASSWORD"])
        db.session.add(admin)
    return admin


@click.command("create-teacher")
@click.argument("username")
@click.argument("display_name")
@click.argument("password")
@with_appcontext
def create_teacher(username: str, display_name: str, password: str) -> None:
    """创建教师账号：flask create-teacher T001 张老师 'Passw0rd'"""
    from .services.security import validate_password

    errors = validate_password(password, student_no=username, name=display_name)
    if errors:
        raise click.ClickException("；".join(errors))
    if User.query.filter_by(username=username).first():
        raise click.ClickException(f"账号 {username} 已存在。")
    user = User(username=username, display_name=display_name, role=ROLE_TEACHER)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    click.echo(f"教师账号已创建：{username}")


@click.command("seed-demo")
@click.option("--reset", is_flag=True, help="清空现有数据后重新生成演示数据")
@with_appcontext
def seed_demo(reset: bool) -> None:
    """生成一套可直接演示的数据（教师/班级/学生/作业/提交）。"""
    if reset:
        db.drop_all()
    db.create_all()
    admin = _ensure_admin()

    teacher = User.query.filter_by(username="t001").first()
    if teacher is None:
        teacher = User(username="t001", display_name="王老师", role=ROLE_TEACHER)
        teacher.set_password("Teacher@2026")
        teacher.must_change_password = False
        db.session.add(teacher)
        db.session.flush()

    course_class = CourseClass.query.filter_by(code="JINR2301").first()
    if course_class is None:
        course_class = CourseClass(
            name="金融工程 2301 班",
            code="JINR2301",
            teacher_id=teacher.id,
            description="演示班级：金融工程 2301",
        )
        db.session.add(course_class)
        db.session.flush()

    students = []
    for index, name in enumerate(["陈晨", "李雷", "韩梅梅", "赵敏", "周杰", "吴迪"], start=1):
        student_no = f"2023010{index:02d}"
        user = User.query.filter_by(username=student_no).first()
        if user is None:
            user = User(
                username=student_no,
                display_name=name,
                role=ROLE_STUDENT,
                must_change_password=False,
            )
            user.set_password("Student@2026")
            db.session.add(user)
            db.session.flush()
        student = Student.query.filter_by(student_no=student_no).first()
        if student is None:
            student = Student(student_no=student_no, name=name, user_id=user.id)
            db.session.add(student)
            db.session.flush()
        if not Enrollment.query.filter_by(class_id=course_class.id, student_id=student.id).first():
            db.session.add(Enrollment(class_id=course_class.id, student_id=student.id))
        students.append(student)

    if not Assignment.query.filter_by(class_id=course_class.id, title="第一次作业：期权定价").first():
        homework = Assignment(
            class_id=course_class.id,
            title="第一次作业：期权定价",
            description="完成 Black-Scholes 定价推导，提交 PDF 报告与代码压缩包。",
            deadline=utcnow() + timedelta(days=7),
            allow_late=True,
            allowed_exts="pdf,docx,zip",
            max_size_mb=20,
            max_files=2,
            naming_template="{class}_{student_no}_{name}_{assignment}_v{version}_{index}",
            folder_name="hw01-option-pricing",
            status=ASSIGNMENT_PUBLISHED,
            created_by=teacher.id,
        )
        db.session.add(homework)
        db.session.flush()
        _sample_submission(homework, students[0], teacher, version=1, late=False)

    if not Assignment.query.filter_by(class_id=course_class.id, title="第二次作业：投资组合优化").first():
        second = Assignment(
            class_id=course_class.id,
            title="第二次作业：投资组合优化",
            description="用 Markowitz 模型给出最优权重，提交 Excel 与说明文档。",
            deadline=utcnow() - timedelta(days=2),
            allow_late=True,
            allowed_exts="xlsx,docx,pdf",
            max_size_mb=10,
            max_files=1,
            naming_template="{class}_{student_no}_{name}_{assignment}",
            folder_name="hw02-portfolio",
            status=ASSIGNMENT_PUBLISHED,
            created_by=teacher.id,
        )
        db.session.add(second)
        db.session.flush()
        _sample_submission(second, students[1], teacher, version=1, late=True)

    db.session.commit()
    click.echo("演示数据已生成：")
    click.echo("  管理员 admin / Admin@2026")
    click.echo("  教师   t001 / Teacher@2026")
    click.echo("  学生   202301001–202301006 / Student@2026")
    click.echo("  班级   金融工程 2301 班（JINR2301）")


def _sample_submission(assignment: Assignment, student: Student, teacher: User, version: int, late: bool) -> None:
    context = naming.build_context(assignment.course_class, student, assignment, version, 1)
    stored_name = naming.build_stored_name(assignment.naming_template, context, "pdf")
    dest = f"{assignment.course_class.code}/{assignment.folder_name}"
    data = f"%PDF-1.4\n% 演示文件：{student.name} {assignment.title}\n".encode("utf-8")
    result = storage.save_bytes(data, dest, stored_name)
    submission = Submission(
        assignment_id=assignment.id,
        student_id=student.id,
        version=version,
        submitted_at=utcnow() - timedelta(days=1 if not late else 2),
        is_late=late,
        note="演示数据",
        file_count=1,
        content_hash=result["sha256"],
    )
    db.session.add(submission)
    db.session.flush()
    db.session.add(
        SubmissionFile(
            submission_id=submission.id,
            original_name=f"{student.name}_作业.pdf",
            stored_name=result["stored_name"],
            relative_path=result["relative_path"],
            ext="pdf",
            size_bytes=result["size_bytes"],
            sha256=result["sha256"],
        )
    )
