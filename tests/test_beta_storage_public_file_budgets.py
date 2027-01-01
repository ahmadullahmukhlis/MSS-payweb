import pytest
from pyweb.filesystem import Storage


def test_public_file_budgets(tmp_path):
    storage = Storage(tmp_path)
    storage.put("a", b"ab")
    storage.put("b", b"cd")
    expected = storage.checksum_many(["a", "b"])
    assert storage.checksum_many(["a", "b"], max_file_bytes=2) == expected
    assert storage.checksum_many(["a", "b"], max_bytes=4, max_file_bytes=2) == expected
    assert storage.file_manifest(["a", "b"], maximum_bytes=4, max_file_bytes=2) == storage.file_manifest(["a", "b"])
    with pytest.raises(ValueError):
        storage.checksum_many(["a", "b"], max_file_bytes=1)
    with pytest.raises(ValueError):
        storage.checksum_many(["a", "b"], max_bytes=4, max_file_bytes=1)
    with pytest.raises(ValueError):
        storage.file_manifest(["a", "b"], max_file_bytes=1)


@pytest.mark.parametrize("budget", [-1, True, 1.5])
def test_invalid_file_budget_on_empty_selection(tmp_path, budget):
    storage = Storage(tmp_path)
    with pytest.raises(ValueError):
        storage.checksum_many([], max_file_bytes=budget)
    with pytest.raises(ValueError):
        storage.file_manifest([], max_file_bytes=budget)


def test_zero_file_budget(tmp_path):
    storage = Storage(tmp_path)
    storage.put("empty", b"")
    assert storage.checksum_many([], max_file_bytes=0) == {}
    assert storage.file_manifest([], max_file_bytes=0) == {}
    assert storage.file_manifest(["empty"], maximum_bytes=0, max_file_bytes=0)["empty"]["size"] == 0
