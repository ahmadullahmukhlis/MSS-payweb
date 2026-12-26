from datetime import datetime,timezone
import pytest
from sqlalchemy import select,func
from pyweb.queue import Job
from pyweb.mail_inbound_queue import InboundMailRecord
from test_mail_inbound_queue import setup,accept,RAW

BEFORE=datetime(2099,1,1,tzinfo=timezone.utc)
POLICY={"actor":"operator","authorize":lambda *a:True}
def done(db,receipt,state="done"):
    with db.transaction() as s:s.get(Job,receipt.job_id).state=state
def retire(service,**options):
    return service.retire_completed("provider",**{"before":BEFORE,**POLICY,**options})
def test_retire_preserves_receipt():
    db,q,s=setup();r=accept(s);done(db,r)
    assert retire(s)=={"selected":1,"retired":1}
    assert not accept(s).created
    assert accept(s).job_id==r.job_id
    with pytest.raises(LookupError):s.read(r.identity,**POLICY)
def test_conflicting_replay():
    db,q,s=setup();r=accept(s);done(db,r);retire(s)
    with pytest.raises(ValueError,match="conflict"):accept(s,RAW+b"x")
@pytest.mark.parametrize("state",["pending","running","failed","cancelled"])
def test_noncompleted_preserved(state):
    db,q,s=setup();r=accept(s);done(db,r,state)
    assert retire(s)["retired"]==0
    assert s.read(r.identity,**POLICY)==RAW
def test_dry_run():
    db,q,s=setup();r=accept(s);done(db,r)
    assert retire(s,dry_run=True)=={"selected":1,"retired":0}
    assert s.read(r.identity,**POLICY)==RAW
def test_cutoff():
    db,q,s=setup();r=accept(s);done(db,r)
    assert retire(s,before=datetime(2000,1,1,tzinfo=timezone.utc))["retired"]==0
def test_source_policy():
    db,q,s=setup();r=accept(s);done(db,r)
    with pytest.raises(PermissionError):retire(s,authorize=lambda *a:False)
    assert not s.inventory("other",**POLICY)["items"]
def test_inventory():
    db,q,s=setup();r=accept(s);done(db,r);retire(s)
    row=s.inventory("provider",**POLICY)["items"][0]
    assert row["identity"]==r.identity and row["retired"] and row["bytes"]==0
    assert "raw" not in row and "digest" not in row
    assert retire(s)["retired"]==0
