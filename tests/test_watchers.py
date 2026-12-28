import logging
from unittest.mock import MagicMock
import pytest
from sqlalchemy import text, update
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb import Database,Model
from pyweb.auth import User
from pyweb.services import Cache,RedisCache,Mailer,Scheduler
from pyweb.advanced import Notifications
from pyweb.distributed import DatabaseCache,DistributedScheduler
from pyweb.watchers import Watchers,WatcherEntry,prune
from pyweb.request_diagnostics import Diagnostics,RequestDiagnosticsMiddleware
from pyweb.watcher_hooks import observed


@pytest.fixture
def setup(tmp_path):
    db=Database('sqlite:///'+str(tmp_path/'watch.db'));Model.metadata.create_all(db.engine)
    w=Watchers(db,slow_ms=0)
    yield db,w
    w.close();db.engine.dispose()


def test_query_model_log_exception_privacy(setup):
    db,w=setup
    with pytest.raises(RuntimeError,match='private error'),w.capture():
        with db.transaction() as s:
            user=User.create(s,email='private@example.org',password_hash='private-hash')
            user.email='changed@example.org';s.flush();s.delete(user)
        logging.warning('private log %s','private argument')
        with db.transaction() as s:s.execute(text('SELECT :x'),{'x':'private sql'})
        raise RuntimeError('private error')
    rows=w.listing()['entries'];kinds={r['kind'] for r in rows}
    assert {'query','model','log','exception'}<=kinds
    assert {r['action'] for r in rows if r['kind']=='model'}=={'insert','update','delete'}
    assert all(r['slow'] for r in w.listing(kind='query')['entries'])
    assert 'private' not in str(rows) and len({r['correlation'] for r in rows})==1
    assert w.listing(slow=True)['entries']==w.listing(kind='query')['entries']
    with pytest.raises(Exception),w.capture():
        with db.transaction() as s:s.execute(text('SELECT * FROM does_not_exist'))
    assert w.listing(kind='query')['entries'][0]['outcome']=='error'


def test_services_and_schedule(setup,monkeypatch):
    db,w=setup
    smtp=MagicMock();monkeypatch.setattr('pyweb.services.smtplib.SMTP',smtp)
    redis=RedisCache.__new__(RedisCache);redis.client=MagicMock();redis.prefix='private-prefix';redis.client.get.return_value=None
    notifications=Notifications();notifications.register('private-channel',lambda r,m:True)
    with w.capture():
        for cache in (Cache(),DatabaseCache(db),redis):
            cache.put('private-key','private-value');cache.get('private-key');cache.forget('private-key')
        Mailer('private-host',starttls=False).send('a@example.org','b@example.org','private subject','private body')
        notifications.send(['private-channel'],'private-recipient','private-message')
    scheduler=Scheduler();scheduler.watchers=w;scheduler.every(1,lambda:None);scheduler.tick(now=1)
    dist=DistributedScheduler(db);dist.watchers=w;dist.every('private-task',1,lambda:None);dist.tick(now=100)
    rows=w.listing()['entries'];assert {'cache','redis','mail','notification','schedule'}<={r['kind'] for r in rows}
    assert len(w.listing(kind='schedule')['entries'])==2
    assert 'private' not in str(rows)


def test_buffer_failure_and_retention(setup,monkeypatch):
    db,w=setup;w.cap=2
    with w.capture() as buf:
        for i in range(5):Cache().get('private-key')
    assert buf.dropped==3 and len(w.listing()['entries'])==2
    with db.transaction() as s:s.execute(update(WatcherEntry).values(recorded=0))
    assert prune(db,1)==2
    with pytest.raises(ValueError):w.listing(kind='invalid')
    with pytest.raises(ValueError):w.listing(limit=101)
    with pytest.raises(ValueError):
        with w.capture('private'):pass
    with w.capture():Cache().get('private')
    first=w.listing(limit=1);assert first['next_before'] is None
    with w.capture():Cache().get('private')
    first=w.listing(limit=1);assert len(w.listing(before=first['next_before'])['entries'])==1


def test_request_correlation_and_exclusions(setup):
    db,w=setup;d=Diagnostics(db,watchers=w);app=FastAPI();app.add_middleware(RequestDiagnosticsMiddleware,diagnostics=d)
    @app.get('/item/{value}')
    def item(value:str):
        Cache().put(value,value)
        with db.transaction() as s:s.execute(text('SELECT 1'))
        return {'ok':True}
    @app.get('/operations/test')
    def excluded():Cache().get('private');return {}
    try:
        with TestClient(app) as c:
            assert c.get('/item/private').status_code==200
            assert c.get('/operations/test').status_code==200
        record=d.listing()['entries'][0]
        rows=w.listing(correlation=record['request_id'])['entries']
        assert {r['kind'] for r in rows}=={'cache','query'}
        assert len(rows)==2 and record['queries']==1
        assert len(w.listing()['entries'])==2
    finally:d.close()


def test_protected_watcher_listing(setup):
    from pyweb.auth import Auth
    from pyweb.advanced import Metrics
    from pyweb.queue import Queue
    from pyweb.operations import operator_router
    db,w=setup;d=Diagnostics(db,watchers=w);auth=Auth(db)
    app=FastAPI();app.include_router(auth.router);app.include_router(operator_router(auth,Queue(db),Metrics(),[1],diagnostics=d))
    with w.capture():Cache().get('private-key')
    try:
        with TestClient(app) as c:
            def token(email):return {'Authorization':'Bearer '+c.post('/auth/register',json={'email':email,'password':'long-test-password'}).json()['access_token']}
            admin=token('admin@example.org');user=token('user@example.org');url='/operations/watchers'
            assert c.get(url).status_code==401 and c.get(url,headers=user).status_code==403
            r=c.get(url,headers=admin);assert r.status_code==200 and r.headers['cache-control']=='no-store'
            assert r.json()['entries'][0]['kind']=='cache' and 'private-key' not in r.text
            assert c.get(url+'?kind=invalid',headers=admin).status_code==400
            assert c.get(url+'?limit=101',headers=admin).status_code==422
            d.watchers=None;assert c.get(url,headers=admin).json()['enabled'] is False
    finally:d.close()


def test_http_redis_atomic_cron_adapters(setup):
    import httpx
    from datetime import datetime,timezone
    from pyweb.http_client import ServiceHttp
    from pyweb.redis_broadcast import RedisBroadcast,RedisSubscription
    from pyweb.cache_atomic import AtomicCache
    from pyweb.cron import CronScheduler
    db,w=setup
    client=httpx.Client(transport=httpx.MockTransport(lambda request:httpx.Response(503)))
    redis=MagicMock();redis.publish.return_value=1;redis.eval.return_value=None
    with w.capture():
        assert ServiceHttp('https://example.test',client=client).with_token('private-token').get('/private-url').status_code==503
        RedisBroadcast(client=redis).publish('private-channel',{'secret':'private-data'})
        pubsub=MagicMock();pubsub.get_message.return_value=None
        assert RedisSubscription(pubsub,'private-channel').receive()==None
        AtomicCache(redis).tags('private-tag').get('private-key')
    client.close()
    scheduler=CronScheduler(db);scheduler.watchers=w
    scheduler.cron('private-cron','* * * * *',lambda:None)
    assert scheduler.tick(datetime(2026,1,1,tzinfo=timezone.utc))[0]['status']=='ran'
    rows=w.listing()['entries']
    assert {'http','redis','cache','schedule'}<={r['kind'] for r in rows}
    assert w.listing(kind='http')['entries'][0]['status']==503
    assert w.listing(kind='http')['entries'][0]['outcome']=='error'
    assert 'private' not in str(rows)


def test_internal_sqlite_begin_excluded_but_user_sql_retained(setup):
    from sqlalchemy.exc import OperationalError
    db,w=setup
    with w.capture():
        with db.transaction() as session:
            session.execute(text("SELECT 1").execution_options(_pyweb_internal_sqlite_begin=True))
            with pytest.raises(OperationalError):
                session.execute(text("BEGIN"))
    rows=w.listing(kind="query")["entries"]
    assert len(rows)==2
    assert [row["outcome"] for row in rows]==["error","ok"]
    assert len({row["correlation"] for row in rows})==1
