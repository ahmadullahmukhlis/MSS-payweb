from pyweb import scheduler_run_key as m
from datetime import datetime,timezone,timedelta
now=datetime(2026,1,1,tzinfo=timezone.utc)
rows=[m.run_identity('a',now),m.run_identity('a',now+timedelta(seconds=1))]

def test_run_identity_inventory_digest():
    assert m.run_identity_inventory_digest(rows)==m.run_identity_inventory_digest(rows[::-1])

def test_run_identity_inventory_verify():
    assert len(m.run_identity_inventory_verify(rows,m.run_identity_inventory_digest(rows)))==2

def test_run_identity_due():
    assert m.run_identity_due(rows,now)==(rows[0],)

def test_run_identity_due_pending():
    assert m.run_identity_due_pending(rows,[rows[0]['key']],now)==()

def test_run_identity_due_plan():
    assert m.run_identity_due_plan(rows,[],now+timedelta(seconds=1),maximum=1)['remaining']==1

def test_run_identity_require_namespace():
    assert m.run_identity_require_namespace(rows,'default')==tuple(rows)

def test_run_identity_dispatch_due():
    assert m.run_identity_dispatch_due(rows,[],now,lambda k:True,lambda v:1)['results'][0]['result']==1

def test_run_identity_require_retained():
    assert len(m.run_identity_require_retained(rows[:1],rows)['added'])==1

def test_run_identity_completed_report():
    assert m.run_identity_completed_report(rows,[rows[0]['key']])['completed']==1

def test_run_identity_require_complete():
    assert m.run_identity_require_complete(rows,[v['key'] for v in rows])['pending']==0
