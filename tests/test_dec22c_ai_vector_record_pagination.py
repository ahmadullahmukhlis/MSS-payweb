import pytest
import pyweb.ai_vector_record_pagination as m
C=m.record_checkpoint("docs")
P={"items":[{"id":"a","characters":5}],"next_cursor":"a"}
def test_checkpoint():assert C["after"]==""
def test_document():assert m.record_checkpoint_document(C)=='{"after":"","collection":"docs"}'
def test_digest():assert len(m.record_checkpoint_digest(C))==64
def test_parse():
    with pytest.raises(PermissionError):m.record_checkpoint_parse(m.record_checkpoint_document(C),"other")
def test_advance():assert m.record_checkpoint_advance(C,P)["after"]=="a"
def test_page(monkeypatch):
    monkeypatch.setattr(m,"record_page",lambda *a,**k:P)
    assert m.record_checkpoint_page(None,C,actor=1,authorize=lambda *_:True)["checkpoint"]["after"]=="a"
def test_iter(monkeypatch):
    monkeypatch.setattr(m,"record_page",lambda *a,**k:{"items":[],"next_cursor":None})
    assert len(tuple(m.record_checkpoint_iter(None,C,actor=1,authorize=lambda *_:True)))==1
def test_collect(monkeypatch):
    monkeypatch.setattr(m,"record_page",lambda *a,**k:P)
    assert m.record_checkpoint_collect(None,C,actor=1,authorize=lambda *_:True,max_characters=0)["checkpoint"]==C
def test_complete():
    with pytest.raises(ValueError):m.record_checkpoint_require_complete({"checkpoint":C})
def test_summary():assert m.record_checkpoint_summary({"items":[],"characters":0,"checkpoint":None})["complete"]
