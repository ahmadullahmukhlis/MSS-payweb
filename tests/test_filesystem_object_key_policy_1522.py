import pytest
from pyweb.filesystem_object_key_policy import object_key,join_key
def test_key():
    assert object_key("a/b.txt")=="a/b.txt"
    assert join_key("a","b.txt")=="a/b.txt"
    with pytest.raises(ValueError): object_key("../a")
    with pytest.raises(ValueError): object_key("a//b")
    with pytest.raises(ValueError): object_key("abc",maximum=2)
