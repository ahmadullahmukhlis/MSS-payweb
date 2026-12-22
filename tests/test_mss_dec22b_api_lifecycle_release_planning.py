from pyweb import http_deprecation_metadata as m
from datetime import datetime,timedelta,timezone
from starlette.responses import Response
now=datetime(2026,1,1,tzinfo=timezone.utc)
rows={'v1':m.lifecycle_document(now,now+timedelta(days=1))}

def test_lifecycle_inventory_document():
    assert m.lifecycle_inventory_document(rows)==rows

def test_lifecycle_inventory_digest():
    assert len(m.lifecycle_inventory_digest(rows))==64

def test_lifecycle_inventory_verify():
    assert m.lifecycle_inventory_verify(rows,m.lifecycle_inventory_digest(rows))==rows

def test_lifecycle_retirement_plan():
    assert 'v1' in m.lifecycle_retirement_plan(rows,now,within=timedelta(days=2))

def test_lifecycle_require_available():
    assert m.lifecycle_require_available(rows,['v1'],now)==('v1',)

def test_lifecycle_inventory_changes():
    assert m.lifecycle_inventory_changes(rows,rows)['changed']==()

def test_lifecycle_require_no_early_sunset():
    assert m.lifecycle_require_no_early_sunset(rows,rows)==rows

def test_lifecycle_route_response():
    assert m.lifecycle_route_response(Response(),rows,'v1').headers['deprecation'].startswith('@')

def test_lifecycle_route_guard():
    assert m.lifecycle_route_guard(rows,'v1',lambda:now)()

def test_lifecycle_release_report():
    assert m.lifecycle_release_report(rows,now,within=timedelta(days=2))['counts']=={'deprecated':1}
