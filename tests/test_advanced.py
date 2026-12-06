import time
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Mapped,mapped_column
from sqlalchemy import String
from pyweb import Application,Database,Model,SoftDeletes,Flags,Search,Encryption,Signer
from pyweb.auth import Auth
from pyweb.accounts import Accounts
from pyweb.queue import Queue,Job
from pyweb.inertia import Inertia
from pyweb.ai import VectorIndex,RAG

class Product(SoftDeletes,Model):
    __tablename__='test_products'
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]=mapped_column(String(100))

@pytest.fixture
def db(tmp_path):
    db=Database('sqlite:///'+str(tmp_path/'test.db'));Model.metadata.create_all(db.engine);return db

def test_orm(db):
    with db.transaction() as s:
        a=Product.create(s,name='alpha');Product.create(s,name='beta')
        assert Product.query(s).page(1,1)['total']==2
        assert Search(Product,['name']).query(s,'ALP').first()==a
        a.delete(s);assert Product.find(s,a.id) is None and Product.query(s).only_trashed().first()==a
        a.restore(s);assert Product.query(s).count()==2

def test_encryption():
    key=Encryption.key();enc=Encryption([key]);token=enc.encrypt(b'secret');assert enc.decrypt(token)==b'secret'
    rotated=Encryption([Encryption.key(),key]);assert rotated.decrypt(rotated.rotate(token))==b'secret'
    signer=Signer(b'x'*32);token=signer.sign({'id':1});assert signer.verify(token)=={'id':1}
    with pytest.raises(ValueError):signer.verify(token+'a')

def test_sessions_and_recovery(db):
    auth=Auth(db,secure_cookies=False);app=Application();app.include_router(auth.router)
    data={'email':'test@example.org','password':'strong-password-123'}
    with TestClient(app) as c:
        token=c.post('/auth/register',json=data).json()['access_token'];h={'Authorization':'Bearer '+token}
        login=c.post('/auth/session/login',json=data);assert login.status_code==200,login.text
        csrf=login.json()['csrf_token'];uid=c.get('/auth/session/me').json()['id']
        assert c.post('/auth/session/logout').status_code==403
        assert c.post('/auth/session/logout',headers={'X-CSRF-Token':csrf}).status_code==204
        assert c.get('/auth/session/me').status_code==401
        verification=auth.accounts.issue(uid,'verify-email');auth.accounts.verify_email(verification)
        with pytest.raises(ValueError):auth.accounts.verify_email(verification)
        reset=auth.accounts.issue(uid,'reset-password');auth.accounts.reset_password(reset,'new-strong-password-123')
        assert c.get('/auth/me',headers=h).status_code==401
        assert c.post('/auth/login',json={**data,'password':'new-strong-password-123'}).status_code==200

def test_mfa(db,monkeypatch):
    auth=Auth(db,encryption=Encryption([Encryption.key()]));app=Application();app.include_router(auth.router)
    data={'email':'test@example.org','password':'strong-password-123'}
    with TestClient(app) as c:
        token=c.post('/auth/register',json=data).json()['access_token'];h={'Authorization':'Bearer '+token};uid=c.get('/auth/me',headers=h).json()['id']
        now=1800000000;monkeypatch.setattr(time,'time',lambda:now)
        secret=Accounts.new_secret();auth.accounts.enable_mfa(uid,secret,Accounts.code(secret,now//30))
        assert c.get('/auth/me',headers=h).status_code==401
        assert c.post('/auth/login',json=data).status_code==401
        now+=30;code=Accounts.code(secret,now//30);assert c.post('/auth/login',json={**data,'otp':code}).status_code==200
        assert c.post('/auth/login',json={**data,'otp':code}).status_code==401

def test_queue_recovery(db):
    q=Queue(db,max_attempts=2);seen=[];q.register('x',seen.append);id=q.dispatch('x',{'value':1})
    with db.transaction() as s:
        j=s.get(Job,id);j.state='running';j.attempts=1;j.lease_until=int(time.time())-1;j.lease_token='old'
    assert q.once() and seen==[{'value':1}] and q.stats()=={'done':1}
    q.register('bad',lambda _:1/0);id=q.dispatch('bad');q.once()
    with db.transaction() as s:s.get(Job,id).available=0
    q.once();assert q.stats()['failed']==1 and q.retry(id)

def test_flags(db):
    flags=Flags(db);assert not flags.active('test');flags.set('test',True);assert flags.active('test');flags.set('test',False);assert not flags.active('test')

def test_inertia():
    from fastapi import Request
    app=Application();inertia=Inertia(version='2')
    @app.get('/page')
    def page(request:Request):return inertia.render(request,'Home',{'name':'<script>alert(1)</script>'})
    with TestClient(app) as c:
        r=c.get('/page');assert 'data-page=' in r.text and '<script>alert(1)</script>' not in r.text
        r=c.get('/page',headers={'X-Inertia':'true','X-Inertia-Version':'2'});assert r.json()['component']=='Home'
        assert c.get('/page',headers={'X-Inertia':'true','X-Inertia-Version':'1'}).status_code==409

def test_ai():
    class Fake:
        def embed(self,text):return [1,0] if text!='banana' else [0,1]
        def complete(self,messages):return messages[-1]['content']
    rag=RAG(Fake(),VectorIndex(2));rag.add('a','apple');rag.add('b','banana');assert rag.answer('apple',1)['sources'][0]['id']=='a'
