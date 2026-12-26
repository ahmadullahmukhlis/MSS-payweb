from itertools import repeat
import pytest
from pyweb.filesystem_paths import path_select_extensions

def test_bounded_extensions():
    assert path_select_extensions(["a.PDF","b.txt"],iter([".PDF"]))==("a.PDF",)
    with pytest.raises(ValueError):path_select_extensions([],repeat(".pdf"))
    with pytest.raises(ValueError):path_select_extensions([],["pdf"])
    with pytest.raises(ValueError):path_select_extensions([],".pdf")
