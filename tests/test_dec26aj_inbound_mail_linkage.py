import json
import pytest
from sqlalchemy import delete
from pyweb.queue import Job
from test_mail_inbound_queue import setup,accept,RAW
from test_dec26y_mail_retirement import BEFORE,POLICY,done,retire

def test_reused_job_id():
    db,q,s=setup();r=accept(s)
    with db.transaction() as tx:
        tx.execute(delete(Job).where(Job.id==r.job_id))
        tx.add(Job(id=r.job_id,name=s.handler,payload=json.dumps({"inbound_mail_id":"0"*64}),available=0,state="done"))
    assert retire(s)["retired"]==0
    assert s.read(r.identity,**POLICY)==RAW
    assert s.delivery_status("provider",**POLICY)["items"][0]["state"]=="unlinked"

def test_wrong_handler():
    db,q,s=setup();r=accept(s);done(db,r)
    with db.transaction() as tx:tx.get(Job,r.job_id).name="other"
    assert retire(s)["retired"]==0

def test_verified_completed():
    db,q,s=setup();r=accept(s);done(db,r)
    assert s.delivery_status("provider",**POLICY)["items"][0]["state"]=="done"
    assert retire(s)["retired"]==1

def test_missing_job():
    db,q,s=setup();r=accept(s)
    with db.transaction() as tx:tx.execute(delete(Job).where(Job.id==r.job_id))
    assert s.delivery_summary("provider",**POLICY)["states"]=={"unlinked":1}

def test_summary():
    db,q,s=setup();r=accept(s);done(db,r)
    assert s.delivery_summary("provider",**POLICY)=={"total":1,"bytes":len(RAW),"retired":0,"states":{"done":1}}
    retire(s)
    assert s.delivery_summary("provider",**POLICY)["retired"]==1

def test_private_metadata():
    db,q,s=setup();accept(s)
    row=s.delivery_status("provider",**POLICY)["items"][0]
    assert set(row)=={"identity","received","bytes","retired","state"}

def test_reviewed_retirement():
    db,q,s=setup();r=accept(s);done(db,r)
    second=s.accept("provider","second",RAW,**POLICY);done(db,second)
    report=s.retire_reviewed("provider",[r.identity],before=BEFORE,**POLICY)
    assert report=={"requested":1,"selected":1,"retired":1}
    assert s.read(second.identity,**POLICY)==RAW

def test_reviewed_dry_run():
    db,q,s=setup();r=accept(s);done(db,r)
    assert s.retire_reviewed("provider",[r.identity],before=BEFORE,dry_run=True,**POLICY)["selected"]==1
    assert s.read(r.identity,**POLICY)==RAW

def test_reviewed_scope():
    db,q,s=setup();r=accept(s);done(db,r)
    assert s.retire_reviewed("other",[r.identity],before=BEFORE,**POLICY)["retired"]==0
    with pytest.raises(PermissionError):s.delivery_summary("provider",actor="u",authorize=lambda *a:False)

def test_duplicate_review():
    db,q,s=setup();r=accept(s);done(db,r)
    with pytest.raises(ValueError):s.retire_reviewed("provider",[r.identity,r.identity],before=BEFORE,**POLICY)
