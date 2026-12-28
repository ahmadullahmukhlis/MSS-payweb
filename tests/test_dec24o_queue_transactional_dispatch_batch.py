import json
import pytest
from pyweb.database import Database
from pyweb.queue import Queue,Job
from pyweb.queue_transactional_dispatch_batch import dispatch_batch,dispatch_authorized,dispatch_authorized_savepoint,dispatch_batch_savepoint

def setup():
    db=Database("sqlite://")
    Job.__table__.create(db.engine)
    q=Queue(db)
    q.register("job",lambda payload:None)
    return db,q

@pytest.mark.parametrize("dispatch",[dispatch_authorized,dispatch_authorized_savepoint])
def test_policy_cannot_modify_validated_payload(dispatch):
    db,q=setup()
    def permit(actor,name,payload):
        payload["nested"][0]=99
        return True
    with db.transaction() as s:
        dispatch(q,[("job",{"nested":[1]},0)],session=s,actor="operator",authorize=permit)
        assert json.loads(Job.query(s).first().payload)=={"nested":[1]}

@pytest.mark.parametrize("dispatch",[dispatch_authorized,dispatch_authorized_savepoint])
def test_async_policy_rejected(dispatch):
    db,q=setup()
    async def permit(*a):return True
    with db.transaction() as s:
        with pytest.raises(TypeError):
            dispatch(q,[("job",{},0)],session=s,actor="operator",authorize=permit)
        assert Job.query(s).count()==0

@pytest.mark.parametrize("dispatch",[dispatch_batch,dispatch_batch_savepoint])
def test_lossy_json_rejected(dispatch):
    db,q=setup()
    with db.transaction() as s:
        for payload in ({1:"x"},{"nested":(1,2)}):
            with pytest.raises(ValueError):dispatch(q,[("job",payload,0)],session=s)
        assert Job.query(s).count()==0
