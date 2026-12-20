import pytest
from pyweb import ai_rag_no_evidence_fallback as m
from types import SimpleNamespace
def provider():return SimpleNamespace(embed=lambda q:[1],complete=lambda messages:"answer")
def hits():return [{"id":"a","text":"evidence"}]

def test_validate_query():
    with pytest.raises(ValueError):m.validate_query(" ",1)

def test_validate_evidence():
    assert m.validate_evidence({"id":"a","text":"b","extra":1})=={"id":"a","text":"b"}

def test_prepare_evidence():
    with pytest.raises(ValueError):m.prepare_evidence(hits()*2)

def test_evidence_report():
    assert m.evidence_report(hits())["ids"]==("a",)

def test_no_evidence():
    assert m.no_evidence()["answer"] is None

def test_answer_messages():
    assert len(m.answer_messages("q",hits()))==2

def test_validate_answer():
    with pytest.raises(ValueError):m.validate_answer("")

def test_answer_evidence():
    assert m.answer_evidence(provider(),"q",[])==m.no_evidence()

def test_answer_authorized():
    r=m.EvidenceRAG(provider(),SimpleNamespace(search=lambda *a:hits()));assert m.answer_authorized(r,"q",actor=1,authorize_query=lambda *a:True,authorize_source=lambda *a:False)==m.no_evidence()

def test_answer_report():
    assert m.answer_report(m.answer_evidence(provider(),"q",hits()))["sources"]==1
