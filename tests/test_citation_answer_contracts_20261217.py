import pytest
from pyweb import ai_rag_citation_id_validation as m
def sources():return [{"id":"a","text":"one"},{"id":"b","text":"two"}]
def answer():return {"answer":"one","citations":["a"]}

def test_source_index():
    with pytest.raises(ValueError):
        m.source_index([{"id":"a"},{"id":"a"}])

def test_validate_answer():
    assert m.validate_answer('{"answer":"one","citations":["a"]}',sources())==answer()

def test_citation_ids():
    assert m.citation_ids(answer(),sources())==("a",)

def test_cited_sources():
    assert m.cited_sources(answer(),sources())[0]["text"]=="one"

def test_uncited_ids():
    assert m.uncited_ids(answer(),sources())==("b",)

def test_citation_coverage():
    assert m.citation_coverage(answer(),sources())==.5

def test_require_citations():
    with pytest.raises(ValueError):
        m.require_citations(answer(),sources(),minimum=2)

def test_require_answer_text():
    with pytest.raises(ValueError):
        m.require_answer_text({"answer":" "})

def test_citation_summary():
    assert m.citation_summary(answer(),sources())["uncited"]==("b",)

def test_cited_answer_report():
    assert m.cited_answer_report('{"answer":"one","citations":["a"]}',sources())["citations"]["coverage"]==.5
