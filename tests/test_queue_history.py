import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import update
from pyweb import Database,Model
from pyweb.auth import Auth
from pyweb.advanced import Metrics
from pyweb.operations import operator_router
from pyweb.queue import Queue,Job
from pyweb.queue_history import QueueAttempt,history,prune


@pytest.fixture
def setup(tmp_path):
    db=Database('sqlite:///'+str(tmp_path/'history.db'))
    Model.metadata.create_all(db.engine)
    q=Queue(db,history=True,max_attempts=2)
    q.register('ok',lambda _:None)
    yield db,q
    db.engine.dispose()


def test_durable_success_retry_failure_and_worker_activity(setup):
    db,q=setup
    def fail(_):raise RuntimeError('private error')
    q.register('fail',fail)
    q.dispatch('ok',{'secret':'private'});assert q.once()
    job=q.dispatch('fail');assert q.once()
    with db.transaction() as s:s.execute(update(Job).where(Job.id==job).values(available=0))
    second=Queue(db,history=True,max_attempts=2);second.register('fail',fail);assert second.once()
    data=history(db,5)
    assert data['attempts']==3 and data['average_runtime_ms']>=0
    assert sum(p['done'] for p in data['points'])==1
    assert sum(p['retried'] for p in data['points'])==1
    assert sum(p['failed'] for p in data['points'])==1
    assert {w['id']:w['attempts'] for w in data['workers']}=={q.worker_id:2,second.worker_id:1}
    assert 'private' not in str(data)


def test_stale_lease_and_disabled_history(setup):
    db,q=setup
    def stale(_):
        with db.transaction() as s:s.execute(update(Job).where(Job.state=='running').values(lease_until=0))
    q.register('stale',stale);q.dispatch('stale');assert q.once()
    assert history(db)['attempts']==0
    other=Queue(db);other.register('stale',lambda _:None);assert other.once()
    assert history(db)['attempts']==0


def test_window_retention_and_empty_buckets(setup,monkeypatch):
    db,q=setup
    monkeypatch.setattr('pyweb.queue_history.time.time',lambda:6000000)
    with db.transaction() as s:
        s.add_all([QueueAttempt(worker=q.worker_id,outcome='done',minute=99999,runtime_ms=10),
                   QueueAttempt(worker=q.worker_id,outcome='failed',minute=97000,runtime_ms=20)])
    data=history(db,2)
    assert data['points'][0]['done']==1 and data['points'][1]['average_runtime_ms'] is None
    assert data['average_runtime_ms']==10 and prune(db,1)==1
    with db.transaction() as s:assert QueueAttempt.query(s).count()==1
    for n in (0,1441,True):
        with pytest.raises(ValueError):history(db,n)
    with pytest.raises(ValueError):prune(db,0)


def test_operator_history_api(setup):
    db,q=setup
    auth=Auth(db);app=FastAPI();app.include_router(auth.router);app.include_router(operator_router(auth,q,Metrics(),[1]))
    q.dispatch('ok');assert q.once()
    with TestClient(app) as c:
        def user(email):return {'Authorization':'Bearer '+c.post('/auth/register',json={'email':email,'password':'long-test-password'}).json()['access_token']}
        a=user('admin@example.org');b=user('user@example.org');url='/operations/queue-history'
        assert c.get(url).status_code==401 and c.get(url,headers=b).status_code==403
        r=c.get(url,headers=a);assert r.status_code==200 and r.json()['attempts']==1 and r.headers['cache-control']=='no-store'
        assert c.get(url+'?minutes=1441',headers=a).status_code==422
        q.history_enabled=False
        assert c.get(url,headers=a).json()=={'enabled':False}
