import pytest
from pyweb.filesystem_paths import path_inventory

@pytest.mark.parametrize("value",[None,4,{"a.txt":True}])
def test_ambiguous_inventory(value):
    with pytest.raises(ValueError):path_inventory(value)
def test_iterator():
    assert path_inventory(iter(["a.txt"]))==("a.txt",)
