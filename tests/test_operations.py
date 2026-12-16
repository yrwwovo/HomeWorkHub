import hashlib
import io
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from app import create_app
from app.extensions import db
from app.models import Submission, SubmissionFile, DownloadLog
from app.services import operations, storage
from .conftest import login
from .test_submission import _submit


def test_activation_required_and_renewed(app, client, student, course_class):
    app.config["REQUIRE_ACTIVATION"] = True
    student.user.password_hash = None
    db.session.commit()
    login(client, "t001", "Teacher@2026")
    url = f"/teacher/classes/{course_class.id}/students/{student.id}/activation"
    assert "生成激活码" in client.get(f"/teacher/classes/{course_class.id}").text
    codes = [re.search('id="activation">([^<]+)', client.post(url).text)[1] for _ in range(2)]
    client.post("/logout")
    data = dict(username=student.student_no, name=student.name,
                password="NewPass@2026", confirm_password="NewPass@2026")
    for code in ("", codes[0]):
        assert client.post("/activate", data=dict(data, activation_code=code)).status_code == 400
    data["activation_code"] = codes[1]
    assert client.post("/activate", data=data).status_code == 302
    assert student.user.check_password("NewPass@2026")
    data.update(password="OtherPass2026", confirm_password="OtherPass2026")
    client.post("/activate", data=data)
    assert student.user.check_password("NewPass@2026")


def test_disk_and_quota(app, client, student, assignment):
    login(client, "202301001", "Student@2026")
    app.config["MIN_FREE_MB"] = 10**12
    _submit(client, assignment)
    assert Submission.query.count() == 0
    assert app.test_cli_runner().invoke(args=["storage-check"]).exit_code != 0
    app.config.update(MIN_FREE_MB=1, CLASS_QUOTA_MB=1)
    _submit(client, assignment, content=b"x" * 1024**2)
    _submit(client, assignment)
    assert Submission.query.count() == 1
    assert operations.class_usage(assignment.class_id) == 1024**2


def test_production_proxy_and_cookie(tmp_path):
    with pytest.raises(RuntimeError):
        create_app(PRODUCTION=True, SECRET_KEY="short")
    app = create_app(PRODUCTION=True, SECRET_KEY="k" * 48, ADMIN_PASSWORD="random-"+"7"*20,
                     PUBLIC_HOST="hub.example.test", SQLALCHEMY_DATABASE_URI="sqlite://",
                     **{k:str(tmp_path/k) for k in ("UPLOAD_ROOT","TRASH_ROOT","TMP_ROOT")})
    c = app.test_client()
    assert c.get("/login").status_code == 403
    headers = {"Host":"hub.example.test", "X-Forwarded-Proto":"https"}
    assert c.get("/login", headers=headers, environ_overrides={"REMOTE_ADDR":"192.0.2.1"}).status_code == 403
    response = c.get("/login", headers=headers)
    assert response.status_code == 200
    assert "Secure" in response.headers["Set-Cookie"]
    assert "Strict-Transport-Security" in response.headers
    assert c.post("/login", headers=headers).status_code == 400
    assert "seed-demo" not in app.cli.commands


@pytest.fixture
def file_app(tmp_path):
    app = create_app(TESTING=True, WTF_CSRF_ENABLED=False, SECRET_KEY="temp",
                     SQLALCHEMY_DATABASE_URI="sqlite:///" + (tmp_path/"test.db").as_posix(),
                     **{k:str(tmp_path/k) for k in ("UPLOAD_ROOT","TRASH_ROOT","TMP_ROOT","BACKUP_ROOT")})
    with app.app_context():
        db.create_all()
        from .conftest import teacher, course_class, student, assignment
        course = course_class.__wrapped__(teacher.__wrapped__(app))
        student.__wrapped__(course)
        hw = assignment.__wrapped__(course, course.teacher)
        yield app, hw
        db.session.remove()
        db.engine.dispose()


def test_concurrent_submission(file_app):
    app, hw = file_app
    url = f"/student/assignments/{hw.id}/submit"
    clients = [app.test_client() for _ in range(4)]
    for c in clients:
        with app.app_context():
            login(c, "202301001", "Student@2026")

    def send(i):
        return clients[i].post(url, data={"files":(io.BytesIO(bytes([i])*2048),"a.pdf")}).status_code

    with ThreadPoolExecutor(4) as pool:
        assert list(pool.map(send, range(4))) == [302]*4
    db.session.remove()
    assert sorted(s.version for s in Submission.query.all()) == [1,2,3,4]
    files = SubmissionFile.query.all()
    assert len({f.relative_path for f in files}) == 4
    assert {storage.absolute_path(f.relative_path).read_bytes() for f in files} == {
        bytes([i])*2048 for i in range(4)}


def test_backup_restore(file_app, tmp_path):
    app, hw = file_app
    c = app.test_client()
    login(c, "202301001", "Student@2026")
    _submit(c, hw)
    f = SubmissionFile.query.one()
    runner = app.test_cli_runner()
    for _ in range(3):
        result = runner.invoke(args=["backup-loop","--once","--keep","2"])
        assert result.exit_code == 0, result.exception
    snapshots = sorted(Path(app.config["BACKUP_ROOT"]).glob("hub-*"))
    assert len(snapshots) == 2
    src = snapshots[-1]
    dest = tmp_path / "recovery"
    args = ["restore-copy", str(src), str(dest)]
    assert runner.invoke(args=args).exit_code == 0
    assert runner.invoke(args=args).exit_code != 0
    assert (dest/"uploads"/f.relative_path).read_bytes() == storage.absolute_path(f.relative_path).read_bytes()
    (src/"uploads"/f.relative_path).write_bytes(b"bad")
    with pytest.raises(ValueError):
        operations.verify(src)


def test_retry_and_ledger(client, student, assignment):
    login(client,"202301001","Student@2026")
    _submit(client,assignment)
    client.post("/logout")
    login(client,"t001","Teacher@2026")
    base = f"/teacher/assignments/{assignment.id}"
    client.get(base+"/download").close()
    batch = DownloadLog.query.one().batch_id
    assert batch[:12] in client.get(base).text
    assert client.get(base+"/download?retry="+batch).status_code == 200
    assert DownloadLog.query.count() == 1
    assert client.post(base+"/received/"+batch).status_code == 302
    assert client.get(base+"/download?mode=new").status_code == 302
    assert "已收齐" in client.get(base+"/download-log").text


def test_write_rollback(client, student, assignment, monkeypatch):
    login(client,"202301001","Student@2026")
    def fail():
        raise RuntimeError("write failure")
    monkeypatch.setattr(db.session,"commit",fail)
    with pytest.raises(RuntimeError):
        _submit(client,assignment)
    assert not list(storage.upload_root().rglob("*.pdf"))
    assert not Submission.query.count()

