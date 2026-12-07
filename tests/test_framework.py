import os,sys,subprocess,json
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from pyweb import Application,Router,Container,Database,Model,Cache,Events,Storage,Gate,Scheduler
from pyweb.config import Settings
from pyweb.auth import Auth,User,Token
from pyweb.queue import Queue,Job
from pyweb.migrations import Migrator
from pyweb.scaffold import new_project,FRONTENDS
from pyweb.services import RateLimiter
from sqlalchemy import inspect

def test_router():
    r=Router()
    @r.get('/hello/{name}')
    def hello(name:str):return {'hello':name}
    with TestClient(Application(r)) as c:
        assert c.get('/hello/world').json()=={'hello':'world'}
        assert c.get('/openapi.json').status_code==200

def test_container():
    c=Container();c.bind('x',lambda _:object(),singleton=True);assert c.resolve('x') is c.resolve('x')

def test_auth(tmp_path):
    db=Database('sqlite:///'+str(tmp_path/'db.sqlite'));Model.metadata.create_all(db.engine)
    auth=Auth(db);app=Application();app.include_router(auth.router)
    with TestClient(app) as c:
        data={'email':'person@example.org','password':'a-strong-password-123'}
        r=c.post('/auth/register',json=data);assert r.status_code==201,r.text
        token=r.json()['access_token'];h={'Authorization':'Bearer '+token}
        assert c.get('/auth/me',headers=h).json()['email']==data['email']
        assert c.post('/auth/register',json=data).status_code==409
        assert c.post('/auth/login',json={**data,'password':'incorrect-password'}).status_code==401
        assert c.post('/auth/login',json=data).status_code==200
        with db.transaction() as s:
            assert s.get(Token,auth.digest(token)).digest!=token
            assert User.query(s).first().password_hash!=data['password']
        assert c.post('/auth/logout',headers=h).status_code==204
        assert c.get('/auth/me',headers=h).status_code==401
        assert c.get('/auth/me').status_code==401

def test_queue(tmp_path):
    db=Database('sqlite:///'+str(tmp_path/'q.sqlite'));Model.metadata.create_all(db.engine)
    q=Queue(db,max_attempts=1);seen=[];q.register('example',seen.append);id=q.dispatch('example',{'x':1});assert q.once();assert seen==[{'x':1}]
    q.register('failure',lambda x:1/0);bad=q.dispatch('failure');assert q.once()
    with db.transaction() as s: assert s.get(Job,id).state=='done' and s.get(Job,bad).state=='failed'
    assert not q.once()

def test_services(tmp_path):
    cache=Cache();cache.put('x',3);assert cache.get('x')==3;cache.forget('x');assert cache.get('x') is None
    events=Events();events.listen('x',lambda x:x+1);assert events.dispatch('x',3)==[4]
    store=Storage(tmp_path/'files');store.put('a/b',b'ok');assert store.get('a/b')==b'ok'
    with pytest.raises(ValueError):store.get('../escape')
    gate=Gate();gate.define('read',lambda user:user=='admin');assert gate.allows('read','admin') and not gate.allows('read','other')
    scheduler=Scheduler();calls=[];scheduler.every(5,lambda:calls.append(1));scheduler.tick(1);scheduler.tick(3);scheduler.tick(6);assert len(calls)==2
    limit=RateLimiter(1,60);assert limit.allow('x') and not limit.allow('x')

@pytest.mark.parametrize('kind',FRONTENDS)
def test_frontend_scaffold(tmp_path,monkeypatch,kind):
    monkeypatch.chdir(tmp_path);p=new_project('demo',kind)
    assert (p/'main.py').exists()
    if kind in ['react','vue','svelte','vanilla']:assert json.loads((p/'frontend/package.json').read_text())['scripts']['build']=='vite build'
    if kind in ['angular','next','nuxt']:
        assert (p/'frontend/package.json').exists()
        assert not (p/'FRONTEND.md').exists()
    if kind=='spring-boot':assert (p/'integrations/spring-boot/HealthClient.java').exists()

def test_migrations_and_cli(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path);p=new_project('demo');db=Database('sqlite:///'+str(p/'database/app.sqlite3'));m=Migrator(db,p/'database/migrations');m.upgrade();m.upgrade();assert 'users' in inspect(db.engine).get_table_names();assert m.rollback();assert m.rollback();assert m.rollback();assert m.rollback();assert m.rollback();assert m.rollback();assert m.rollback();assert m.rollback();assert m.rollback();assert m.rollback();assert m.rollback();assert m.rollback();assert m.rollback();assert m.rollback();assert 'users' not in inspect(db.engine).get_table_names()
    env={**os.environ,'PYTHONPATH':str(Path(__file__).resolve().parents[1]/'src'),'DATABASE_URL':'sqlite:///database/app.sqlite3'}
    def cli(*args):
        result=subprocess.run([sys.executable,'-m','pyweb.cli',*args],cwd=p,env=env,capture_output=True,text=True)
        assert result.returncode==0, result.stderr
        return result
    cli('migrate');assert '/api/health' in cli('route:list').stdout;cli('make:controller','ProductController');assert (p/'app/controllers/ProductController.py').exists();cli('queue:dispatch','example','--payload','{"value":1}');assert 'Processed' in cli('queue:once').stdout
    result=subprocess.run([sys.executable,'-m','pytest','-q'],cwd=p,env=env,capture_output=True,text=True);assert result.returncode==0,result.stdout+result.stderr

@pytest.mark.parametrize('kind',['flutter','react-native','swift','kotlin'])
def test_removed_frontend_choices(tmp_path,monkeypatch,kind):
    monkeypatch.chdir(tmp_path)
    with pytest.raises(ValueError,match='Unknown frontend'):
        new_project('demo',kind)
    assert not (tmp_path/'demo').exists()
    env={**os.environ,'PYTHONPATH':str(Path(__file__).resolve().parents[1]/'src')}
    for args in [('new','demo','--frontend',kind),('frontend',kind)]:
        result=subprocess.run([sys.executable,'-m','pyweb.cli',*args],env=env,capture_output=True,text=True)
        assert result.returncode==2
        assert 'invalid choice' in result.stderr
