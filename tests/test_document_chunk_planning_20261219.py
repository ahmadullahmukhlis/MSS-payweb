import pytest
from pyweb import ai_retrieval_document_chunk_ingestion as m
from types import SimpleNamespace
from unittest.mock import patch

def test_validate_document():
    with pytest.raises(ValueError):m.validate_document("a","",max_bytes=10)

def test_validate_chunk_settings():
    with pytest.raises(ValueError):m.validate_chunk_settings(2,2,10)

def test_chunk_spans():
    assert m.chunk_spans("abcdef",chunk_chars=4,overlap=1)==((0,4),(3,6))

def test_document_prefix():
    assert len(m.document_prefix("a"))==65

def test_chunk_plan():
    assert m.chunk_plan("a","abc",chunk_chars=2,overlap=0)[1]["start"]==2

def test_document_report():
    assert m.document_report("a","abc",chunk_chars=2,overlap=1)["embedding_bytes"]==4

def test_require_embedding_budget():
    with pytest.raises(ValueError):m.require_embedding_budget("a","abc",max_total_bytes=2)

def test_ingest_checked():
    with patch.object(m,"ingest_document",return_value=1):assert m.ingest_checked(None,None,"a","abc")==1

def test_ingest_authorized():
    with pytest.raises(PermissionError):m.ingest_authorized(SimpleNamespace(collection="c"),None,"a","abc",actor=1,authorize=lambda *a:False)

def test_ingest_report():
    with patch.object(m,"ingest_document",return_value=1):assert m.ingest_report(SimpleNamespace(collection="c"),None,"a","abc",actor=1,authorize=lambda *a:True)["stored"]==1
