import pytest
from pyweb.filesystem_paths import path_select_names
def test_normalized_names():
    assert path_select_names(["dir/a.txt"],["./a.txt"])==("dir/a.txt",)
    with pytest.raises(ValueError):path_select_names([],["a"]*1001)
