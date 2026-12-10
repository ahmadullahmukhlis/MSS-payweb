from pyweb.database import Database
from pyweb.agents import VectorRecord,PersistentVectorIndex
from pyweb.ai_vector_collection_dimension_audit import audit_vectors
def test_audit():
    db=Database("sqlite://")
    VectorRecord.__table__.create(db.engine)
    index=PersistentVectorIndex(db,"docs",2)
    index.put("ok",[1,0],"text")
    with db.transaction() as s:s.add(VectorRecord(collection="docs",key="bad",vector="[1]",text="bad"))
    assert audit_vectors(index)=={"checked":2,"invalid":["bad"],"truncated":False}
