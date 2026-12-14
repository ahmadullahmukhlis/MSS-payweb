import pytest
from pyweb.database import Database
from pyweb.agents import VectorRecord
from pyweb.ai_authorized_collection_rag import ScopedRAG
class Provider:
    def embed(self,text):return [1.,0.]
    def complete(self,messages):return "answer"
def test_scope():
    db=Database("sqlite://")
    VectorRecord.__table__.create(db.engine)
    rag=ScopedRAG(db,Provider(),2,lambda actor,name,action:actor==name)
    rag.add("a","a","doc","public within a")
    with pytest.raises(PermissionError):rag.answer("b","a","question")
    assert rag.answer("a","a","question")["sources"][0]["id"]=="doc"
