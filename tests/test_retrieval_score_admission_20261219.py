import pytest
from pyweb import ai_retrieval_score_threshold as m
from types import SimpleNamespace
def hits():return [{"id":"a","score":.8,"text":"x"},{"id":"b","score":.3,"text":"y"}]

def test_validate_threshold():
    with pytest.raises(ValueError):m.validate_threshold(True)

def test_validate_hit():
    with pytest.raises(ValueError):m.validate_hit({"id":"a","text":"x","score":2})

def test_checked_hits():
    with pytest.raises(ValueError):m.checked_hits(hits()*2)

def test_filter_hits():
    assert [h["id"] for h in m.filter_hits(hits(),.5)]==["a"]

def test_rank_hits():
    assert m.rank_hits(hits()[::-1])[0]["id"]=="a"

def test_score_report():
    assert m.score_report(hits(),.5)["rejected"]==1

def test_require_evidence():
    with pytest.raises(LookupError):m.require_evidence(hits(),.9)

def test_search_checked():
    i=SimpleNamespace(search=lambda v,l:hits());assert m.search_checked(i,[1],limit=2)[0]["id"]=="a"

def test_search_authorized():
    i=SimpleNamespace(search=lambda v,l:hits());assert m.search_authorized(i,[1],actor=1,authorize=lambda *a:False)==()

def test_StrictThresholdIndex():
    i=SimpleNamespace(search=lambda v,l:hits());assert len(m.StrictThresholdIndex(i).search([1],2))==1
