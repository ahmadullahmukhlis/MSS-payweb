"""Run against disposable, empty services only; never use a production database."""
import os,tempfile
from pathlib import Path
from pyweb import Database
from pyweb.scaffold import new_project
from pyweb.migrations import Migrator
from pyweb.distributed import DatabaseCache,SharedRateLimiter,BroadcastBus,Leases
from pyweb.auth import User
from pyweb.queue import Queue
from sqlalchemy import inspect

def main():
    url=os.environ['PYWEB_TEST_DATABASE_URL'];db=Database(url)
    if inspect(db.engine).get_table_names(): raise RuntimeError('Test database must be empty')
    old=Path.cwd()
    with tempfile.TemporaryDirectory() as temp:
        os.chdir(temp)
        try:
            root=new_project('demo','api');m=Migrator(db,root/'database/migrations');m.upgrade()
            with db.transaction() as s: assert User.create(s,email='isolated@example.org',password_hash='test-only').id
            a,b=DatabaseCache(db),DatabaseCache(db);a.put('integration',{'ok':1});assert b.get('integration')=={'ok':1}
            limiter=SharedRateLimiter(db,2,60,'integration');assert limiter.allow('test') and limiter.allow('test') and not limiter.allow('test')
            bus=BroadcastBus(db);bus.publish('test',{'id':1});assert bus.poll('test')[0]['payload']=={'id':1}
            lease=Leases(db);owner=lease.acquire('test',30);assert owner and not lease.acquire('test',30) and lease.release('test',owner)
            q=Queue(db);seen=[];q.register('test',seen.append);q.dispatch('test',{'ok':1});assert q.once() and seen==[{'ok':1}]
            from concurrent.futures import ThreadPoolExecutor
            from pyweb.queue_callbacks import reconcile
            q.register('notify',seen.append)
            group=q.batch([('test',{'member':1})],on_success='notify',on_finally='notify')
            assert q.once()
            with ThreadPoolExecutor(max_workers=4) as pool:
                counts=list(pool.map(lambda _:reconcile(db),range(8)))
            assert sum(counts)==2
            assert q.once() and q.once() and not q.once()
            assert seen[-2:]==[{'group_id':group,'event':'success'},{'group_id':group,'event':'finally'}]
            assert q.group_status(group)['counts']=={'done':1}
            assert all(v['state']=='done' for v in q.group_callbacks(group).values())
            from pyweb.queue_history import history
            telemetry=Queue(db,history=True,max_attempts=1);telemetry.register('test',seen.append)
            telemetry.dispatch('test',{'telemetry':True});assert telemetry.once()
            report=history(db,5)
            assert report['attempts']==1 and sum(p['done'] for p in report['points'])==1
            assert report['workers'][0]['id']==telemetry.worker_id
            from pyweb.queue_supervision import WorkerRegistry,SupervisedWorker
            registry=WorkerRegistry(db)
            with SupervisedWorker(telemetry) as worker:
                ident=telemetry.worker_id
                telemetry.dispatch('test',{'supervised':True})
                assert registry.pause(ident) and not worker.tick()
                assert registry.listing()[0]['state']=='paused'
                assert registry.pause(ident,False) and worker.tick()
                assert registry.listing()[0]['state']=='idle'
            assert registry.listing()[0]['state']=='stopped'
            from pyweb.request_diagnostics import Diagnostics,RequestDiagnosticsMiddleware
            from fastapi import FastAPI
            from fastapi.testclient import TestClient
            from sqlalchemy import text
            diagnostics=Diagnostics(db);app=FastAPI()
            app.add_middleware(RequestDiagnosticsMiddleware,diagnostics=diagnostics)
            @app.get('/diagnostic/{value}')
            def diagnostic(value:str):
                with db.transaction() as s:s.execute(text('SELECT :value'),{'value':value})
                return {'ok':True}
            try:
                with TestClient(app) as client:assert client.get('/diagnostic/private-test-value').status_code==200
                records=diagnostics.listing()['entries']
                assert len(records)==1 and records[0]['queries']==1 and records[0]['route']=='/diagnostic/{value}'
                assert 'private-test-value' not in str(records)
            finally:diagnostics.close()
            from pyweb.watchers import Watchers
            watchers=Watchers(db,slow_ms=0)
            try:
                with watchers.capture():
                    a.put('watcher-integration',{'ok':True})
                    assert a.get('watcher-integration')=={'ok':True}
                assert watchers.listing(kind='query')['entries']
                assert watchers.listing(kind='cache')['entries']
                assert watchers.listing(slow=True)['entries']
            finally:watchers.close()
            from pydantic import BaseModel
            from pyweb.live_components import Transition
            from pyweb.live_advanced import AdvancedLive
            class LiveState(BaseModel):
                size:int=0
            class LiveInput(BaseModel):
                token:str
            live=AdvancedLive(db,lambda user,name,action:True,lambda user:user)
            def consume(user,state,data,session):
                return Transition(LiveState(size=len(live.consume_upload(session,user,data.token))))
            live.register('integration',LiveState,'{{ size }}',lambda user:LiveState(),lambda user,state:state.model_dump(),actions={'consume':(LiveInput,consume)})
            live_app=FastAPI();live_app.include_router(live.router(lambda:'integration-user'))
            with TestClient(live_app) as client:
                mounted=client.post('/live-components/integration/mount').json()
                url='/live-components/integration/'+mounted['instance']
                upload=client.post(url+'/upload',content=b'x'*270000,headers={'content-type':'application/octet-stream'})
                assert upload.status_code==200
                response=client.post(url,json={'version':0,'action':'consume','patch':{},'data':{'token':upload.json()['upload']}})
                assert response.status_code==200 and response.json()['html']=='270000'
            if os.getenv('PYWEB_TEST_REDIS_URL'):
                from pyweb.services import RedisCache
                import secrets
                r=RedisCache(os.environ['PYWEB_TEST_REDIS_URL'],prefix='pyweb-integration:'+secrets.token_hex(8)+':');r.put('test',{'ok':1});assert r.get('test')=={'ok':1};r.forget('test');assert r.get('test') is None
                from pyweb.redis_broadcast import RedisBroadcast
                namespace='integration-'+secrets.token_hex(8)
                publisher=RedisBroadcast(os.environ['PYWEB_TEST_REDIS_URL'],namespace=namespace)
                subscriber=RedisBroadcast(os.environ['PYWEB_TEST_REDIS_URL'],namespace=namespace)
                other=RedisBroadcast(os.environ['PYWEB_TEST_REDIS_URL'],namespace=namespace+'-other')
                try:
                    with subscriber.subscribe('orders') as subscription:
                        assert other.publish('orders',{'private':True})['subscribers']==0
                        assert publisher.publish('unrelated',{'private':True})['subscribers']==0
                        sent=publisher.publish('orders',{'id':1})
                        assert sent['subscribers']>=1
                        assert subscription.receive(timeout=5)=={'id':sent['id'],'payload':{'id':1}}
                        assert subscription.receive(timeout=.1) is None
                finally:
                    publisher.close();subscriber.close();other.close()
            applied=m.status()
            assert applied and all(done for _,done in applied)
            for _ in applied: assert m.rollback()
            assert not m.rollback()
            assert set(inspect(db.engine).get_table_names())=={'pyweb_migrations'}
        finally:os.chdir(old);db.engine.dispose()
    print('PASS: migration, data, queue, shared rate limit, cache, broadcasts and rollback')
if __name__=='__main__':main()
