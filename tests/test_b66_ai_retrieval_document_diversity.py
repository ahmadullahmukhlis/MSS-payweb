
import pytest
from pyweb.ai_retrieval_document_diversity import diverse_hits

@pytest.mark.parametrize("field,value", [
    ("id"," "), ("id","a\n"), ("id","x"*257), ("id","\ud800"),
    ("document"," "), ("document","a\x7f"), ("document","x"*257"), ("document","\ud800"),
])
def test_invalid_identity(field,value):
    record=dict(id="a",document="b",score=.8)
    record[field]=value
    with pytest.raises(ValueError): diverse_hits([record])

@pytest.mark.parametrize("identity", ["x"*256,"کابل"])
def test_valid_identity(identity):
    assert diverse_hits([dict(id=identity,document=identity,score=.8)])[0]["id"]==identity
