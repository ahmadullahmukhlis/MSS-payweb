from pyweb.database import Database
from pyweb.agents import VectorRecord
from pyweb.ai_embedding_model_collection_contract import EmbeddingContract
def test_contract():
    db=Database("sqlite://")
    VectorRecord.__table__.create(db.engine)
    a=EmbeddingContract("local","model",2)
    b=EmbeddingContract("local","model",2,"2")
    a.index(db,"tenant").put("doc",[1,0],"old model")
    assert b.index(db,"tenant").search([1,0])==[]
    assert a.index(db,"other").search([1,0])==[]
    assert a.index(db,"tenant").search([1,0])[0]["id"]=="doc"
