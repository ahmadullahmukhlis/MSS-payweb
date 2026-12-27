import pytest
from pyweb.filesystem import Storage


def test_append_stream(tmp_path):
    disk = Storage(tmp_path)
    assert disk.append_stream("a", [b"a", b"b"]) == 2
    assert disk.append_stream("a", [b"c"]) == 3
    assert disk.get("a") == b"abc"


def test_append(tmp_path):
    disk = Storage(tmp_path)
    disk.put("a", b"a")
    disk.append("a", b"b")
    assert disk.get("a") == b"ab"
    with pytest.raises(ValueError):
        disk.append("a", b"c", max_bytes=2)
    assert disk.get("a") == b"ab"


def test_prepend(tmp_path):
    disk = Storage(tmp_path)
    disk.prepend("a", b"b")
    disk.prepend("a", b"a")
    assert disk.get("a") == b"ab"
    with pytest.raises(ValueError):
        disk.prepend("a", b"c", max_bytes=2)
    assert disk.get("a") == b"ab"


def test_append_text(tmp_path):
    disk = Storage(tmp_path)
    disk.append_text("a", "é")
    with pytest.raises(ValueError):
        disk.append_text("a", "é", max_bytes=3)
    assert disk.get_text("a") == "é"


def test_prepend_text(tmp_path):
    disk = Storage(tmp_path)
    disk.put_text("a", "world")
    disk.prepend_text("a", "hello ")
    assert disk.get_text("a") == "hello world"
    with pytest.raises(TypeError):
        disk.prepend_text("a", b"invalid")
