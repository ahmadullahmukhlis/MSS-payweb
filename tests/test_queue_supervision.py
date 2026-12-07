import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb import Database,Model
from pyweb.auth import Auth
from pyweb.advanced import Metrics
from pyweb.operations import operator_router
from pyweb.queue import Queue
from pyweb.queue_supervision import WorkerRegistry,SupervisedWorker,Worker


@pytest.fixture
def setup(tmp_path):
    db=Database('sqlite:///'+str(tmp_path/'workers.db'))
    Model.metadata.create_all(db.engine)
    q=Queue(db,supervision=True)
    yield db,q
    db.engine.dispose()


def test_pause_resume_at_polling_boundary(setup):
    db,q=setup;seen=[];q.register('job',seen.append)
    registry=WorkerRegistry(db)
    q.dispatch('job',1)
    with SupervisedWorker(q) as worker:
        ident=q.worker_id
        assert registry.pause(ident)
        assert not worker.tick() and seen==[]
        assert registry.listing()[0]['state']=='paused'
        assert registry.pause(ident,False)
        assert worker.tick() and seen==[1]
        assert registry.listing()[0]['state']=='idle'
    assert registry.listing()[0]['state']=='stopped'
    assert not registry.pause(ident)


def test_inflight_pause_and_cooperative_heartbeat(setup,monkeypatch):
    db,q=setup;clock=[100];monkeypatch.setattr('pyweb.queue_supervision.time.time',lambda:clock[0])
    registry=WorkerRegistry(db)
    def job(_,context):
        ident=q.worker_id
        assert registry.pause(ident)
        clock[0]=110
        assert context.heartbeat()
        row=registry.listing()[0]
        assert row['state']=='busy' and row['pause_requested'] and row['last_seen']==110
    q.register('job',job,with_context=True);q.dispatch('job');q.dispatch('job')
    with SupervisedWorker(q) as worker:
        assert worker.tick()
        assert not worker.tick()
        assert q.stats()=={'done':1,'pending':1}


def test_stale_prune_and_invalid_controls(setup,monkeypatch):
    db,q=setup;clock=[100];monkeypatch.setattr('pyweb.queue_supervision.time.time',lambda:clock[0])
    registry=WorkerRegistry(db,ttl=5);ident='a'*32;registry.start(ident)
    clock[0]=105
    assert registry.listing()[0]['state']=='stale'
    assert registry.poll(ident)
    assert registry.listing()[0]['state']=='busy'
    clock[0]+=86406
    assert registry.prune(1)==1 and registry.listing()==[]
    with pytest.raises(RuntimeError):registry.poll(ident)
    with pytest.raises(ValueError):registry.pause('invalid')
    with pytest.raises(ValueError):registry.prune(0)


def test_context_cleanup_and_unique_run_ids(setup):
    db,q=setup;registry=WorkerRegistry(db)
    with pytest.raises(RuntimeError,match='test exit'):
        with SupervisedWorker(q):
            first=q.worker_id
            raise RuntimeError('test exit')
    assert q._supervisor is None
    with SupervisedWorker(q):assert q.worker_id!=first
    assert all(row['state']=='stopped' for row in registry.listing())


def test_operator_controls(setup):
    db,q=setup;auth=Auth(db);app=FastAPI();app.include_router(auth.router);app.include_router(operator_router(auth,q,Metrics(),[1]))
    with SupervisedWorker(q), TestClient(app) as c:
        def token(email):return {'Authorization':'Bearer '+c.post('/auth/register',json={'email':email,'password':'long-test-password'}).json()['access_token']}
        a=token('admin@example.org');b=token('user@example.org');url='/operations/workers';ident=q.worker_id
        for method,path in [('GET',url),('POST',url+'/'+ident+'/pause'),('POST',url+'/'+ident+'/resume')]:
            assert c.request(method,path).status_code==401
            assert c.request(method,path,headers=b).status_code==403
        assert c.get(url,headers=a).json()['workers'][0]['id']==ident
        assert c.post(url+'/'+ident+'/pause',headers=a).json()=={'pause_requested':True}
        assert c.post(url+'/'+ident+'/resume',headers=a).json()=={'pause_requested':False}
        assert c.post(url+'/'+'f'*32+'/pause',headers=a).status_code==404
        q.supervision_enabled=False
        assert c.get(url,headers=a).json()=={'enabled':False,'workers':[]}
        assert c.post(url+'/'+ident+'/pause',headers=a).status_code==409
