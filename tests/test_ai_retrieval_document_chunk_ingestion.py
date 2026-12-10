import pytest
from pyweb.database import Database
from pyweb.agents import VectorRecord,PersistentVectorIndex
from pyweb.ai_retrieval_document_chunk_ingestion import ingest_document
class Provider:
    def embed(self,text):return [1,0]
def test_ingest():
    db=Database("sqlite://")
    VectorRecord.__table__.create(db.engine)
    index=PersistentVectorIndex(db,"docs",2)
    assert ingest_document(index,Provider(),"a","abcdef",chunk_chars=3,overlap=1)==3
    with pytest.raises(ValueError):ingest_document(index,Provider(),"a","abcdef",chunk_chars=2,overlap=0,max_chunks=1)
    assert len(index.search([1,0]))==3
    assert ingest_document(index,Provider(),"a","new",chunk_chars=3,overlap=0)==1
    assert index.search([1,0])[0]["text"]=="new"
