from pyweb.database import Database
from pyweb.agents import PersistentVectorIndex,VectorRecord
from pyweb.ai_vector_collection_inventory import collection_inventory
def test_inventory():
    db=Database("sqlite://")
    VectorRecord.__table__.create(db.engine)
    PersistentVectorIndex(db,"a",2).put("doc",[1,0],"one")
    PersistentVectorIndex(db,"b",2).put("doc",[0,1],"two")
    assert collection_inventory(db,allowed=["a","c"])=={"a":1,"c":0}
