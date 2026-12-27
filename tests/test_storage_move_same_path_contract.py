import pytest
from pyweb.filesystem import Storage

@pytest.mark.parametrize("overwrite", [False, True])
@pytest.mark.parametrize("destination", ["folder/file.txt", "folder/./file.txt"])
def test_move_same_path_preserves_file(tmp_path, overwrite, destination):
    storage = Storage(tmp_path)
    storage.put("folder/file.txt", b"data")
    storage.move("folder/file.txt", destination, overwrite=overwrite)
    assert storage.get("folder/file.txt") == b"data"
    assert storage.files() == ["folder/file.txt"]

def test_move_missing_same_path_still_fails(tmp_path):
    storage = Storage(tmp_path)
    with pytest.raises(FileNotFoundError):
        storage.move("missing", "missing", overwrite=False)

def test_move_distinct_destination_preserves_no_overwrite(tmp_path):
    storage = Storage(tmp_path)
    storage.put("source", b"source")
    storage.put("target", b"target")
    with pytest.raises(FileExistsError):
        storage.move("source", "target", overwrite=False)
    assert storage.get("source") == b"source"
    assert storage.get("target") == b"target"
