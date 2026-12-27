import pytest
from pyweb.agents import PersistentVectorIndex
def test_export(monkeypatch):
    x=PersistentVectorIndex(None,"docs",2)
    monkeypatch.setattr(x,"keys_page",lambda **kw:{"keys":("a",),"next_cursor":None})
    monkeypatch.setattr(x,"records",lambda keys:{"a":{"id":"a","vector":[1,0],"text":"hello"}})
    assert x.export_page()["records"][0]["id"]=="a"
    with pytest.raises(ValueError):x.export_page(max_bytes=2)
