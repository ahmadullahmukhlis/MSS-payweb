from pyweb.database import Database
from pyweb.agent_checkpoint_store import Checkpoint,Checkpoints

def test_checkpoint():
    db=Database("sqlite://")
    Checkpoint.__table__.create(db.engine)
    c=Checkpoints(db)
    c.start("u","r",{"step":0})
    assert c.load("other","r") is None
    assert c.save("u","r",0,{"step":1})
    assert not c.save("u","r",0,{"step":2})
    assert c.load("u","r")== (1,{"step":1})
