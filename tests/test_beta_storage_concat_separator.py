import pytest
from pyweb.filesystem import Storage


def test_concatenate_separator(tmp_path):
    storage = Storage(tmp_path)
    storage.put("a", b"ab")
    storage.put("b", b"")
    storage.put("c", b"cd")
    assert storage.concatenate_files(
        ["a", "b", "c"], "out", max_bytes=6,
        max_source_bytes=2, separator=b"|") == 6
    assert storage.get("out") == b"ab||cd"
    with pytest.raises(ValueError, match="byte limit exceeded"):
        storage.concatenate_files(["a", "c"], "out", max_bytes=4,
                                  separator=b"|", overwrite=True)
    assert storage.get("out") == b"ab||cd"


def test_separator_preflight_and_single_source(tmp_path):
    storage = Storage(tmp_path)
    storage.put("a", b"a")
    with pytest.raises(TypeError):
        storage.concatenate_files(["a"], "out", max_bytes=1, separator="|")
    with pytest.raises(ValueError, match="byte limit exceeded"):
        storage.concatenate_files(["a", "a"], "out", max_bytes=0, separator=b"|")
    assert not storage.exists("out")
    assert storage.concatenate_files(["a"], "out", max_bytes=1, separator=b"|") == 1
    assert storage.get("out") == b"a"
