import pytest
from pyweb.agents import PersistentVectorIndex
def test_import(monkeypatch):
    x=PersistentVectorIndex(None,"docs",2)
    monkeypatch.setattr(x,"put_many",lambda rows:len(rows))
    row={"id":"a","vector":[1,0],"text":"ok"}
    assert x.import_page([row])==1
    with pytest.raises(ValueError):x.import_page([row,row])
    with pytest.raises(ValueError):x.import_page([row],max_bytes=2)
