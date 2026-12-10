import pytest
from pyweb.ai_rag_citation_id_validation import validate_cited_answer
def test_citations():
    sources=[{"id":"doc1"}]
    assert validate_cited_answer('{"answer":"text","citations":["doc1"]}',sources)["citations"]==["doc1"]
    with pytest.raises(ValueError):validate_cited_answer('{"answer":"text","citations":["invented"]}',sources)
    with pytest.raises(ValueError):validate_cited_answer('{"answer":"a","answer":"b","citations":[]}',sources)
