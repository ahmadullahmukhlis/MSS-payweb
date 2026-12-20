import pytest
from pyweb.filesystem_paths import is_descendant

def test_ancestry():
    assert is_descendant("a/b/c.txt", "a")
    assert not is_descendant("ab/c.txt", "a")
    assert is_descendant("a", "a", inclusive=True)
    with pytest.raises(ValueError):
        is_descendant("../a", "a")
