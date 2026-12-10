import hashlib,pytest
from pyweb.database import Database
from pyweb.agents import VectorRecord,PersistentVectorIndex
from pyweb.ai_vector_document_removal_service import remove_document
def test_remove():
    db=Database("sqlite://")
    VectorRecord.__table__.create(db.engine)
    idx=PersistentVectorIndex(db,"docs",2)
    key=hashlib.sha256(b"a").hexdigest()+":0"
    idx.put(key,[1,0],"text")
    idx.put("other",[1,0],"other")
    with pytest.raises(PermissionError):remove_document(idx,"a",actor=2,authorize=lambda *a:False)
    assert remove_document(idx,"a",actor=1,authorize=lambda *a:True)==1
    assert idx.search([1,0])[0]["id"]=="other"
