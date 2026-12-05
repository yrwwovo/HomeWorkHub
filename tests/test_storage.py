"""存储服务：哈希、冲突改名、回收站。"""
import hashlib
import io

import pytest
from werkzeug.datastructures import FileStorage

from app.services import storage


def test_save_upload_computes_sha_and_size(app):
    payload = b"%PDF-1.4 hello"
    result = storage.save_upload(
        FileStorage(stream=io.BytesIO(payload), filename="x.pdf"), "C1/hw01", "report.pdf"
    )
    assert result["size_bytes"] == len(payload)
    assert result["sha256"] == hashlib.sha256(payload).hexdigest()
    assert result["stored_name"] == "report.pdf"
    assert storage.absolute_path(result["relative_path"]).read_bytes() == payload


def test_conflict_appends_version_suffix(app):
    first = storage.save_upload(
        FileStorage(stream=io.BytesIO(b"a"), filename="a.pdf"), "C1/hw01", "same.pdf"
    )
    second = storage.save_upload(
        FileStorage(stream=io.BytesIO(b"b"), filename="b.pdf"), "C1/hw01", "same.pdf"
    )
    assert first["stored_name"] == "same.pdf"
    assert second["stored_name"] == "same_v2.pdf"
    assert first["relative_path"] != second["relative_path"]


def test_empty_file_rejected(app):
    with pytest.raises(storage.StorageError):
        storage.save_upload(
            FileStorage(stream=io.BytesIO(b""), filename="empty.pdf"), "C1/hw01", "empty.pdf"
        )


def test_move_to_trash_removes_source(app):
    result = storage.save_upload(
        FileStorage(stream=io.BytesIO(b"data"), filename="a.pdf"), "C1/hw01", "a.pdf"
    )
    storage.move_to_trash(result["relative_path"])
    assert not storage.absolute_path(result["relative_path"]).exists()


def test_resolve_under_blocks_escape(app):
    with pytest.raises(storage.StorageError):
        storage.resolve_under(storage.upload_root(), "../outside.txt")
