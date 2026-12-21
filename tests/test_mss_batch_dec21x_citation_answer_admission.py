from pyweb import ai_rag_citation_id_validation as m
import pytest
sources=[{'id':'a','text':'A'},{'id':'b','text':'B'}]
answer={'answer':'Example','citations':['a']}

def test_citation_count():
    assert m.citation_count(answer,sources)==1

def test_citation_contains():
    assert m.citation_contains(answer,sources,'a')

def test_citation_missing_required():
    assert m.citation_missing_required(answer,sources,['b'])==('b',)

def test_citation_require_sources():
    assert m.citation_require_sources(answer,sources,['a'])==('a',)

def test_citation_require_complete():
    assert m.citation_require_complete(answer,sources[:1])==('a',)

def test_citation_answer_bytes():
    assert m.citation_answer_bytes(answer)==7

def test_citation_document():
    assert m.citation_document(answer,sources)==answer

def test_citation_digest():
    assert len(m.citation_digest(answer,sources))==64

def test_citation_changes():
    assert m.citation_changes(answer,{'answer':'B','citations':['b']},sources)['removed']==('a',)

def test_citation_quality_gate():
    assert m.citation_quality_gate('{"answer":"Example","citations":["a"]}',sources,required=['a'])['coverage']==0.5
