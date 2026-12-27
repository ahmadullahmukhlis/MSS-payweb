import pytest
from pyweb.agents import PersistentVectorIndex
def test_selection():
    x=PersistentVectorIndex(None,"docs",2)
    with pytest.raises(PermissionError):x.remove_selected(["a"])
    for keys in ([],["a","a"],[" "]):
        with pytest.raises(ValueError):x.remove_selected(keys,confirmed=True)
