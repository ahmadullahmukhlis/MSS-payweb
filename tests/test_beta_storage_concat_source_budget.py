import pytest
from pyweb.filesystem import Storage


def test_concatenate_source_budget(tmp_path):
    storage = Storage(tmp_path)
    storage.put("a", b"ab")
    storage.put("b", b"cd")
    assert storage.concatenate_files(["a", "b"], "out", max_bytes=4, max_source_bytes=2) == 4
    assert storage.get("out") == b"abcd"
    for limits in ({"max_bytes": 4, "max_source_bytes": 1}, {"max_bytes": 3}):
        with pytest.raises(ValueError, match="byte limit exceeded"):
            storage.concatenate_files(["a", "b"], "out", overwrite=True, **limits)
        assert storage.get("out") == b"abcd"


@pytest.mark.parametrize("limit", [-1, True, 1.5])
def test_invalid_source_budget(tmp_path, limit):
    storage = Storage(tmp_path)
    with pytest.raises(ValueError, match="Invalid source byte budget"):
        storage.concatenate_files(["a"], "out", max_bytes=4, max_source_bytes=limit)
    assert not storage.exists("out")


def test_zero_source_budget(tmp_path):
    storage = Storage(tmp_path)
    storage.put("a", b"")
    assert storage.concatenate_files(["a"], "out", max_bytes=0, max_source_bytes=0) == 0
    assert storage.get("out") == b""
