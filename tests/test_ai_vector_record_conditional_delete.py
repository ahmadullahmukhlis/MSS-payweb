import hashlib,pytest
from pyweb.database import Database
from pyweb.agents import VectorRecord,PersistentVectorIndex
from pyweb.ai_vector_record_conditional_delete import remove_if_unchanged
def test_delete():
    db=Database("sqlite://")
    VectorRecord.__table__.create(db.engine)
    index=PersistentVectorIndex(db,"docs",2)
    index.put("a",[1,0],"new")
    policy=lambda actor,c,k,action:actor=="owner"
    digest=lambda text:hashlib.sha256(text.encode()).hexdigest()
    with pytest.raises(PermissionError):remove_if_unchanged(db,"docs","a",digest("new"),actor="other",authorize=policy)
    assert not remove_if_unchanged(db,"docs","a",digest("old"),actor="owner",authorize=policy)
    assert remove_if_unchanged(db,"docs","a",digest("new"),actor="owner",authorize=policy)
    assert index.search([1,0])==[]
