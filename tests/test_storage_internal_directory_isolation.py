import pytest
from pyweb.filesystem import Storage

@pytest.mark.parametrize("recursive", [True, False])
def test_reserved_directory_not_listed(tmp_path, recursive):
    storage = Storage(tmp_path)
    storage.put("public/a.txt", b"a")
    hidden = tmp_path / ".pyweb-upload-private"
    hidden.mkdir()
    (hidden / "secret.txt").write_bytes(b"secret")
    assert storage.directories(recursive=recursive) == ["public"]
    assert storage.files(recursive=recursive) == (["public/a.txt"] if recursive else [])
    with pytest.raises(ValueError):
        storage.get(".pyweb-upload-private/secret.txt")

def test_nested_reserved_directory_and_symlink_not_traversed(tmp_path):
    storage = Storage(tmp_path)
    storage.put("public/a.txt", b"a")
    hidden = tmp_path / "public" / ".pyweb-upload-private"
    hidden.mkdir()
    (hidden / "secret.txt").write_bytes(b"secret")
    (tmp_path / "public" / "alias").symlink_to(hidden, target_is_directory=True)
    assert storage.directories(recursive=True) == ["public"]
    assert storage.files() == ["public/a.txt"]
    assert storage.files("public") == ["public/a.txt"]
