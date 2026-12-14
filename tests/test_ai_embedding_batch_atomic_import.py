import pytest
from pyweb.database import Database
from pyweb.agents import PersistentVectorIndex,VectorRecord
from pyweb.ai_embedding_batch_atomic_import import import_vectors
def test_atomic():
    db=Database("sqlite://")
    VectorRecord.__table__.create(db.engine)
    index=PersistentVectorIndex(db,"a",2)
    with pytest.raises(ValueError):import_vectors(index,[("x",[1,0],"ok"),("y",[0,0],"bad")])
    assert index.search([1,0])==[]
    assert import_vectors(index,[("x",[1,0],"ok"),("y",[0,1],"other")])==2
    assert len(index.search([1,0]))==2
