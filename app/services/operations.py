"""Single-host operations. All writers and backups share the same filesystem lock."""
import hashlib
import time
import shutil
import sqlite3
import tempfile
from contextlib import closing, contextmanager
from functools import wraps
from pathlib import Path
from datetime import datetime, timezone

import click
from flask import current_app, request
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError, OperationalError

from ..extensions import db
from ..models import Assignment, Submission, SubmissionFile
from . import storage

MiB = 1024 ** 2


@contextmanager
def exclusive():
    # SQLite releases the lock even on process exit. Never lock the application DB here.
    path = storage.upload_root() / ".operations.sqlite"
    with closing(sqlite3.connect(path, timeout=30)) as guard:
        guard.execute("BEGIN IMMEDIATE")
        yield


def serialized(fn):
    @wraps(fn)
    def run(*args, **kwargs):
        for attempt in range(2):
            try:
                with exclusive():
                    db.session.expire_all()
                    return fn(*args, **kwargs)
            except (IntegrityError, OperationalError, sqlite3.OperationalError):
                db.session.rollback()
                if attempt:
                    current_app.logger.exception("Write contention")
                    return "系统繁忙，操作未完成，请刷新核对后重试。", 503
                for upload in request.files.getlist("files"):
                    upload.stream.seek(0)
    return run


def class_usage(class_id):
    return db.session.query(func.coalesce(func.sum(SubmissionFile.size_bytes), 0)).join(
        Submission, Submission.id == SubmissionFile.submission_id
    ).join(Assignment, Assignment.id == Submission.assignment_id).filter(
        Assignment.class_id == class_id, Submission.status != "deleted"
    ).scalar()


def capacity():
    cfg = current_app.config
    free = min(shutil.disk_usage(cfg[k]).free for k in ("UPLOAD_ROOT", "TMP_ROOT", "TRASH_ROOT"))
    return free, cfg["MIN_FREE_MB"] * MiB


def check_upload(class_id, size):
    free, reserve = capacity()
    if free < reserve + size:
        return "磁盘余量低于安全阈值，请联系管理员扩容。"
    if class_usage(class_id) + size > current_app.config["CLASS_QUOTA_MB"] * MiB:
        return "班级存储配额不足，请联系教师。"
    return None


def verify(root):
    root = Path(root).resolve()
    with closing(sqlite3.connect((root / "app.db").as_uri() + "?mode=ro", uri=True)) as conn:
        if conn.execute("pragma integrity_check").fetchone() != ("ok",):
            raise ValueError("数据库完整性检查失败")
        if conn.execute("pragma foreign_key_check").fetchone():
            raise ValueError("外键不一致")
        rows = conn.execute("""SELECT relative_path,sha256 FROM submission_files f
            JOIN submissions s ON s.id=f.submission_id WHERE s.status!='deleted'""")
        count = 0
        for name, expected in rows:
            with storage.resolve_under(root / "uploads", name).open("rb") as f:
                if hashlib.file_digest(f, "sha256").hexdigest() != expected:
                    raise ValueError("备份附件校验失败")
            count += 1
        return count


def snapshot():
    cfg = current_app.config
    target = Path(cfg["BACKUP_ROOT"]).resolve()
    source = db.engine.url.database
    if db.engine.dialect.name != "sqlite" or not source or not Path(source).is_file():
        raise ValueError("备份需要文件型 SQLite")
    for key in ("UPLOAD_ROOT", "TRASH_ROOT"):
        if target.is_relative_to(Path(cfg[key]).resolve()):
            raise ValueError("备份目录不能在上传或回收目录内")
    target.mkdir(mode=0o700, parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    final = target / ("hub-" + stamp)
    with tempfile.TemporaryDirectory(dir=target) as tmp:
        stage = Path(tmp) / "snapshot"
        stage.mkdir(mode=0o700)
        with exclusive():
            with closing(sqlite3.connect(source)) as src, closing(sqlite3.connect(stage / "app.db")) as dst:
                src.backup(dst)
                dst.execute("PRAGMA journal_mode=DELETE")
            for key, folder in (("UPLOAD_ROOT","uploads"), ("TRASH_ROOT","trash")):
                shutil.copytree(cfg[key], stage / folder, ignore=shutil.ignore_patterns(".operations.sqlite*"))
        n = verify(stage)
        (stage / "verified.txt").write_text(f"{stamp} files={n}", encoding="utf8")
        stage.rename(final)
    return final


def register(app):
    @app.cli.command("backup")
    def backup():
        click.echo(str(snapshot()))

    @app.cli.command("restore-copy")
    @click.argument("source", type=click.Path(exists=True, file_okay=False, path_type=Path))
    @click.argument("destination", type=click.Path(path_type=Path))
    def restore(source, destination):
        if destination.exists() or destination.resolve().is_relative_to(source.resolve()):
            raise click.ClickException("仅允许恢复到独立的新目录")
        verify(source)
        destination = destination.resolve()
        with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
            stage = Path(tmp) / "restored"
            shutil.copytree(source, stage)
            count = verify(stage)
            stage.rename(destination)
        click.echo(f"已恢复并校验 {count} 个未撤回附件")

    @app.cli.command("backup-loop")
    @click.option("--hours", default=24, type=click.IntRange(1,168))
    @click.option("--keep", default=7, type=click.IntRange(2,90))
    @click.option("--once", is_flag=True)
    def scheduled(hours, keep, once):
        """Run as one supervised service. Only prune verified snapshots created here."""
        while True:
            try:
                latest = snapshot()
                click.echo(f"已校验 {latest}")
                copies = sorted(p for p in latest.parent.glob("hub-????????T????????????Z")
                                if not p.is_symlink() and (p / "verified.txt").is_file()
                                and (p / ".automatic").is_file())
                (latest / ".automatic").touch()
                for old in copies[:max(0, len(copies) + 1 - keep)]:
                    if old.parent == latest.parent and old.resolve() == old:
                        shutil.rmtree(old)
            except Exception:
                app.logger.exception("自动备份失败，请检查磁盘及权限")
                if once:
                    raise
                time.sleep(900)
                continue
            if once:
                return
            time.sleep(hours * 3600)

    @app.cli.command("storage-watch")
    @click.option("--minutes", default=15, type=click.IntRange(1,1440))
    @click.pass_context
    def monitor(ctx, minutes):
        while True:
            try:
                ctx.invoke(check)
            except Exception:
                app.logger.exception("存储巡检告警")
            finally:
                db.session.remove()
            time.sleep(minutes * 60)

    @app.cli.command("storage-check")
    def check():
        free, reserve = capacity()
        click.echo(f"free={free//MiB} MiB reserve={reserve//MiB} MiB")
        if free < reserve:
            raise click.ClickException("磁盘空间不足")
        warnings = []
        for cid, in db.session.query(Assignment.class_id).distinct():
            used = class_usage(cid)
            click.echo(f"class={cid} used={used} bytes")
            if used >= app.config["CLASS_QUOTA_MB"] * MiB * .9:
                warnings.append(str(cid))
        if warnings:
            raise click.ClickException("以下班级已达到 90% 配额：" + ", ".join(warnings))

