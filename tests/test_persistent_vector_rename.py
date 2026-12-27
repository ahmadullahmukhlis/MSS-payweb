import pytest
from pyweb.agents import PersistentVectorIndex
def test_rename_validation(monkeypatch):
    x=PersistentVectorIndex(None,"docs",2)
    monkeypatch.setattr(x,"contains",lambda k:k=="a")
    assert x.rename_record("a","a")
    assert not x.rename_record("b","b")
    with pytest.raises(ValueError):x.rename_record("a"," ")
