import json
import pytest
from sqlalchemy import select
from pyweb.database import Database
from pyweb.event_outbox_dispatch import EventOutbox,OutboxEvent,enqueue_authorized,outbox_enqueue_manifest,outbox_manifest_digest,outbox_consumer_process

def setup():
    db=Database("sqlite://")
    OutboxEvent.__table__.create(db.engine)
    return db,EventOutbox(db,None)

@pytest.mark.parametrize("manifest",[False,True])
def test_authorization_cannot_change_approved_payload(manifest):
    db,outbox=setup()
    entries=[("created",{"nested":[1]})]
    def policy(actor,name,payload):
        payload["nested"][0]=99
        return True
    with db.transaction() as s:
        if manifest:
            outbox_enqueue_manifest(outbox,s,entries,outbox_manifest_digest(entries),actor="owner",authorize=policy)
        else:
            enqueue_authorized(outbox,s,entries,actor="owner",authorize=policy)
        assert json.loads(s.scalar(select(OutboxEvent.payload)))=={"nested":[1]}

def test_async_policy_and_lossy_payload_rejected():
    db,outbox=setup()
    async def policy(*args):return True
    with db.transaction() as s:
        with pytest.raises(TypeError):enqueue_authorized(outbox,s,[("created",{})],actor="owner",authorize=policy)
        with pytest.raises(ValueError):outbox.enqueue(s,"created",{1:"x"})
        assert s.scalar(select(OutboxEvent.id)) is None

def test_corrupt_stored_event_not_acknowledged():
    db,outbox=setup()
    with db.transaction() as s:
        s.add(OutboxEvent(name="created",payload='{"x":1,"x":2}',delivered=0))
        s.flush()
        with pytest.raises(ValueError):
            outbox_consumer_process(s,1,"created",lambda *a:pytest.fail("unexpected handler"))
        assert s.scalar(select(OutboxEvent.delivered))==0
