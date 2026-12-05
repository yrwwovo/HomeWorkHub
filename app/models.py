"""数据模型：用户、班级、学生、选课、作业、提交、文件、下载台账、审计日志。"""
from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db
from .utils import utcnow

ROLE_STUDENT = "student"
ROLE_TEACHER = "teacher"
ROLE_ADMIN = "admin"

ASSIGNMENT_DRAFT = "draft"
ASSIGNMENT_PUBLISHED = "published"
ASSIGNMENT_CLOSED = "closed"

SUBMISSION_SUBMITTED = "submitted"
SUBMISSION_DELETED = "deleted"


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=True)
    role = db.Column(db.String(20), nullable=False, default=ROLE_STUDENT, index=True)
    display_name = db.Column(db.String(64), nullable=False)
    must_change_password = db.Column(db.Boolean, nullable=False, default=False)
    auth_version = db.Column(db.Integer, nullable=False, default=1)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    last_login_at = db.Column(db.DateTime, nullable=True)

    student = db.relationship("Student", back_populates="user", uselist=False)
    classes = db.relationship("CourseClass", back_populates="teacher", lazy="dynamic")
    audit_logs = db.relationship("AuditLog", back_populates="actor", lazy="dynamic")

    # ---- 密码 ----
    def set_password(self, raw: str) -> None:
        self.password_hash = generate_password_hash(raw)

    def check_password(self, raw: str) -> bool:
        return bool(self.password_hash) and check_password_hash(self.password_hash, raw)

    # ---- 角色 ----
    @property
    def is_teacher(self) -> bool:
        return self.role == ROLE_TEACHER

    @property
    def is_student(self) -> bool:
        return self.role == ROLE_STUDENT

    @property
    def is_admin(self) -> bool:
        return self.role == ROLE_ADMIN

    def has_password(self) -> bool:
        return bool(self.password_hash)


class CourseClass(db.Model):
    __tablename__ = "classes"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False)
    code = db.Column(db.String(32), unique=True, nullable=False, index=True)
    teacher_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    description = db.Column(db.String(255), nullable=True)
    is_archived = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    teacher = db.relationship("User", back_populates="classes")
    enrollments = db.relationship(
        "Enrollment", back_populates="course_class", cascade="all, delete-orphan", lazy="dynamic"
    )
    assignments = db.relationship(
        "Assignment", back_populates="course_class", cascade="all, delete-orphan", lazy="dynamic"
    )

    @property
    def student_count(self) -> int:
        return self.enrollments.count()


class Student(db.Model):
    __tablename__ = "students"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), unique=True, nullable=False)
    student_no = db.Column(db.String(32), unique=True, nullable=False, index=True)
    name = db.Column(db.String(64), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    user = db.relationship("User", back_populates="student")
    enrollments = db.relationship("Enrollment", back_populates="student", lazy="dynamic")
    submissions = db.relationship("Submission", back_populates="student", lazy="dynamic")

    def class_ids(self) -> set[int]:
        return {e.class_id for e in self.enrollments.all()}


class Enrollment(db.Model):
    __tablename__ = "enrollments"
    __table_args__ = (db.UniqueConstraint("class_id", "student_id", name="uq_enrollment"),)

    id = db.Column(db.Integer, primary_key=True)
    class_id = db.Column(db.Integer, db.ForeignKey("classes.id"), nullable=False, index=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False, index=True)
    joined_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    course_class = db.relationship("CourseClass", back_populates="enrollments")
    student = db.relationship("Student", back_populates="enrollments")


class Assignment(db.Model):
    __tablename__ = "assignments"

    id = db.Column(db.Integer, primary_key=True)
    class_id = db.Column(db.Integer, db.ForeignKey("classes.id"), nullable=False, index=True)
    title = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=False, default="")
    deadline = db.Column(db.DateTime, nullable=True)
    allow_late = db.Column(db.Boolean, nullable=False, default=False)
    allowed_exts = db.Column(db.String(255), nullable=False, default="pdf,docx,zip")
    max_size_mb = db.Column(db.Integer, nullable=False, default=20)
    max_files = db.Column(db.Integer, nullable=False, default=1)
    naming_template = db.Column(db.String(200), nullable=False)
    folder_name = db.Column(db.String(50), nullable=False)
    status = db.Column(db.String(20), nullable=False, default=ASSIGNMENT_DRAFT, index=True)
    created_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    course_class = db.relationship("CourseClass", back_populates="assignments")
    submissions = db.relationship(
        "Submission", back_populates="assignment", cascade="all, delete-orphan", lazy="dynamic"
    )

    @property
    def ext_list(self) -> list[str]:
        return [e for e in (self.allowed_exts or "").split(",") if e]

    def accepts_ext(self, ext: str) -> bool:
        return ext.lower() in self.ext_list

    @property
    def is_published(self) -> bool:
        return self.status == ASSIGNMENT_PUBLISHED

    def is_open(self) -> bool:
        """仍在正常提交窗口内（已发布且未过截止时间）。"""
        if self.status != ASSIGNMENT_PUBLISHED:
            return False
        return self.deadline is None or utcnow() <= self.deadline

    def late_allowed(self) -> bool:
        """过了截止时间但仍允许迟交。"""
        return self.status == ASSIGNMENT_PUBLISHED and self.allow_late

    def accepts_submission(self) -> bool:
        return self.is_open() or self.late_allowed()

    def is_late_submission(self) -> bool:
        return self.deadline is not None and utcnow() > self.deadline


class Submission(db.Model):
    __tablename__ = "submissions"
    __table_args__ = (
        db.UniqueConstraint("assignment_id", "student_id", "version", name="uq_submission_version"),
        db.Index("ix_submission_assignment_student", "assignment_id", "student_id", "status"),
    )

    id = db.Column(db.Integer, primary_key=True)
    assignment_id = db.Column(db.Integer, db.ForeignKey("assignments.id"), nullable=False, index=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False, index=True)
    version = db.Column(db.Integer, nullable=False, default=1)
    status = db.Column(db.String(20), nullable=False, default=SUBMISSION_SUBMITTED)
    submitted_at = db.Column(db.DateTime, nullable=False, default=utcnow, index=True)
    is_late = db.Column(db.Boolean, nullable=False, default=False)
    note = db.Column(db.String(255), nullable=True)
    content_hash = db.Column(db.String(64), nullable=True, index=True)
    file_count = db.Column(db.Integer, nullable=False, default=1)
    deleted_at = db.Column(db.DateTime, nullable=True)

    assignment = db.relationship("Assignment", back_populates="submissions")
    student = db.relationship("Student", back_populates="submissions")
    files = db.relationship(
        "SubmissionFile", back_populates="submission", cascade="all, delete-orphan", lazy="selectin"
    )

    @property
    def is_effective(self) -> bool:
        return self.status != SUBMISSION_DELETED

    @property
    def file(self):
        return self.files[0] if self.files else None

    @property
    def status_label(self) -> str:
        if self.status == SUBMISSION_DELETED:
            return "已撤回"
        if self.is_late:
            return "迟交"
        return "已提交"


class SubmissionFile(db.Model):
    __tablename__ = "submission_files"

    id = db.Column(db.Integer, primary_key=True)
    submission_id = db.Column(db.Integer, db.ForeignKey("submissions.id"), nullable=False, index=True)
    original_name = db.Column(db.String(255), nullable=False)
    stored_name = db.Column(db.String(255), nullable=False)
    relative_path = db.Column(db.String(500), nullable=False)
    ext = db.Column(db.String(16), nullable=False)
    size_bytes = db.Column(db.Integer, nullable=False)
    sha256 = db.Column(db.String(64), nullable=False, index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    submission = db.relationship("Submission", back_populates="files")

    # 两个便捷别名，模板/导出里少写一层
    @property
    def name(self) -> str:
        return self.stored_name

    @property
    def size(self) -> int:
        return self.size_bytes


class DownloadLog(db.Model):
    __tablename__ = "download_logs"
    __table_args__ = (
        db.Index("ix_download_teacher_assignment_submission", "teacher_id", "assignment_id", "submission_id"),
    )

    id = db.Column(db.Integer, primary_key=True)
    teacher_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    assignment_id = db.Column(db.Integer, db.ForeignKey("assignments.id"), nullable=False)
    submission_id = db.Column(db.Integer, db.ForeignKey("submissions.id"), nullable=False)
    file_id = db.Column(db.Integer, db.ForeignKey("submission_files.id"), nullable=True)
    batch_id = db.Column(db.String(36), nullable=True, index=True)
    kind = db.Column(db.String(16), nullable=False, default="single")  # single / batch
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow, index=True)


class AuditLog(db.Model):
    __tablename__ = "audit_logs"

    id = db.Column(db.Integer, primary_key=True)
    actor_user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True, index=True)
    actor_role = db.Column(db.String(20), nullable=True)
    action = db.Column(db.String(64), nullable=False, index=True)
    target_type = db.Column(db.String(32), nullable=True)
    target_id = db.Column(db.String(64), nullable=True)
    detail_json = db.Column(db.Text, nullable=True)
    ip = db.Column(db.String(64), nullable=True)
    user_agent = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow, index=True)

    actor = db.relationship("User", back_populates="audit_logs")


class ImportBatch(db.Model):
    __tablename__ = "import_batches"

    id = db.Column(db.Integer, primary_key=True)
    class_id = db.Column(db.Integer, db.ForeignKey("classes.id"), nullable=False, index=True)
    teacher_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    filename = db.Column(db.String(255), nullable=True)
    total_rows = db.Column(db.Integer, nullable=False, default=0)
    valid_rows = db.Column(db.Integer, nullable=False, default=0)
    invalid_rows = db.Column(db.Integer, nullable=False, default=0)
    report_json = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    course_class = db.relationship("CourseClass")
