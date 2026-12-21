import pytest
from pyweb.database import Database
from pyweb.agent_checkpoint_store import Checkpoint,Checkpoints,CheckpointService
@pytest.fixture
def svc():
    db=Database("sqlite://");Checkpoint.__table__.create(db.engine)
    try:yield CheckpointService(Checkpoints(db),lambda actor,owner,*_:actor==owner)
    finally:db.dispose()
def test_require(svc):
    with pytest.raises(PermissionError):svc.require("a","b","run","read")
def test_create(svc):assert svc.create("a","a","run",{})==0
def test_read(svc):assert svc.read("a","a","missing") is None
def test_existing(svc):
    with pytest.raises(LookupError):svc.require_existing("a","a","missing")
def test_replace(svc):
    svc.create("a","a","run",{});assert svc.replace("a","a","run",0,{"x":1})==1
    with pytest.raises(RuntimeError):svc.replace("a","a","run",0,{})
def test_transform(svc):
    svc.create("a","a","run",1);svc.transform("a","a","run",lambda v:v+1)
    assert svc.read("a","a","run")== (1,2)
def test_merge(svc):
    svc.create("a","a","run",{"a":1});svc.merge_object("a","a","run",{"b":2})
    assert svc.read("a","a","run")[1]=={"a":1,"b":2}
def test_delete(svc):
    svc.create("a","a","run",{});assert not svc.delete("a","a","run",1)
    assert svc.delete("a","a","run",0)
def test_copy(svc):
    svc.create("a","a","run",{"a":1});svc.copy("a","a","run","copy")
    assert svc.read("a","a","copy")== (0,{"a":1})
def test_metadata(svc):
    svc.create("a","a","run",{});assert svc.metadata("a","a","run")=={"version":0,"bytes":2}
