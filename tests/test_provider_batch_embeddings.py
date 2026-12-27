import pytest
from pyweb.ai import OpenAICompatible

def test_batch(monkeypatch):
    p=OpenAICompatible("https://example.com","key","chat","embed",client=object())
    monkeypatch.setattr(p,"_post",lambda path,data:{"data":[{"index":1,"embedding":[0,1]},{"index":0,"embedding":[1,0]}]})
    assert p.embed_many(["a","b"])==[[1,0],[0,1]]
    with pytest.raises(ValueError): p.embed_many([])
    with pytest.raises(ValueError): p.embed_many(["x"*1048577])
    monkeypatch.setattr(p,"_post",lambda *args:{"data":[{"index":0,"embedding":[1]},{"index":0,"embedding":[2]}]})
    with pytest.raises(ValueError): p.embed_many(["a","b"])
    monkeypatch.setattr(p,"_post",lambda *args:{"data":[{"index":0,"embedding":[1]},{"index":1,"embedding":[2,3]}]})
    with pytest.raises(ValueError): p.embed_many(["a","b"])
