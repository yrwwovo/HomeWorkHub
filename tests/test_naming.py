"""命名规则与文件夹安全。"""
import pytest

from app.services import naming


def test_render_stem_substitutes_tokens():
    context = {
        "class": "JINR2301",
        "class_code": "JINR2301",
        "student_no": "202301001",
        "name": "陈晨",
        "assignment": "第一次作业",
        "date": "20261204",
        "version": "1",
        "index": "1",
    }
    assert (
        naming.render_stem("{class}_{student_no}_{name}_{assignment}", context)
        == "JINR2301_202301001_陈晨_第一次作业"
    )


def test_validate_template_requires_student_no():
    errors = naming.validate_template("{class}_{name}_{assignment}")
    assert any("student_no" in e for e in errors)


def test_validate_template_rejects_path_chars():
    errors = naming.validate_template("{student_no}/../{name}")
    assert errors


def test_sanitize_component_windows_reserved_and_illegal():
    assert "/" not in naming.sanitize_component("a/b:c?")
    assert naming.sanitize_component("CON").upper() != "CON"
    assert naming.sanitize_component("   ") == "NA"


def test_build_stored_name_keeps_extension_lowercased():
    context = naming.build_context(
        type("C", (), {"code": "C1", "name": "一班"})(),
        type("S", (), {"student_no": "001", "name": "张三"})(),
        type("A", (), {"title": "作业一"})(),
        2,
    )
    name = naming.build_stored_name("{student_no}_{name}_{version}", context, "PDF")
    assert name.endswith(".pdf")
    assert name.startswith("001_张三_v2")


def test_build_stored_name_truncates_long_names():
    context = {
        "class": "C",
        "class_code": "C",
        "student_no": "001",
        "name": "名" * 200,
        "assignment": "作业",
        "date": "20260101",
        "version": "1",
        "index": "1",
    }
    name = naming.build_stored_name("{student_no}_{name}", context, "pdf")
    assert len(name) <= naming.MAX_STEM_LEN + 4


def test_validate_folder_name_blocks_traversal():
    assert naming.validate_folder_name("..")
    assert naming.validate_folder_name("a/b")
    assert naming.validate_folder_name("hw01") == []


def test_unknown_token_rejected():
    with pytest.raises(naming.NamingError):
        naming.build_stored_name("{student_no}_{unknown}", {"student_no": "1"}, "pdf")
