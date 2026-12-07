import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import update
from pyweb import Database,Model
from pyweb.auth import Auth
from pyweb.advanced import Metrics
from pyweb.queue import Queue,Job
from pyweb.operations import operator_router


@pytest.fixture
def setup(tmp_path):
    db=Database('sqlite:///'+str(tmp_path/'ops.db'))
    auth=Auth(db,secure_cookies=False);Model.metadata.create_all(db.engine)
    queue=Queue(db,max_attempts=1);queue.register('item',lambda _:None)
    def fail(_):raise ValueError('never reveal error text')
    queue.register('broken',fail);queue.register('notify',lambda _:None)
    job=queue.dispatch('broken',{'secret':'private-payload'});assert queue.once()
    group=queue.batch([('item',1),('item',2)],on_finally='notify')
    app=FastAPI();app.include_router(auth.router);app.include_router(operator_router(auth,queue,Metrics(),[1]),prefix='/api')
    with TestClient(app) as client:
        def register(email):return {'Authorization':'Bearer '+client.post('/auth/register',json={'email':email,'password':'operator-test-password'}).json()['access_token']}
        yield client,db,queue,job,group,register('operator@example.org'),register('user@example.org')
    db.engine.dispose()


def test_authorization_all_data_and_mutations(setup):
    c,_,_,job,group,admin,user=setup
    for method,path in [('GET','/queues'),('GET','/metrics'),('GET','/groups/'+group),('POST',f'/queues/{job}/retry'),('POST','/groups/'+group+'/cancel')]:
        assert c.request(method,'/api/operations'+path).status_code==401
        assert c.request(method,'/api/operations'+path,headers=user).status_code==403
    r=c.get('/api/operations/queues',headers=admin)
    assert r.status_code==200 and r.headers['cache-control']=='no-store'
    assert 'private-payload' not in r.text and 'lease_token' not in r.text and 'error' not in r.text


def test_filters_pagination_and_expired_leases(setup):
    c,db,q,job,group,admin,_=setup
    url='/api/operations/queues'
    first=c.get(url,params={'limit':2},headers=admin).json()
    second=c.get(url,params={'limit':2,'before':first['next_before']},headers=admin).json()
    assert len(first['jobs'])==len(second['jobs'])==2 and second['next_before'] is None
    assert not {x['id'] for x in first['jobs']}&{x['id'] for x in second['jobs']}
    failed=c.get(url,params={'state':'failed'},headers=admin).json()
    assert [x['id'] for x in failed['jobs']]==[job]
    rows=c.get(url,params={'group':group},headers=admin).json()['jobs']
    assert len(rows)==3 and sum(x['is_callback'] for x in rows)==1
    with db.transaction() as s:s.execute(update(Job).where(Job.id==rows[-1]['id']).values(state='running',lease_until=0,lease_token='private-lease'))
    r=c.get(url,params={'state':'running'},headers=admin)
    assert r.json()['expired_leases']==1 and r.json()['jobs'][0]['lease_expired'] and 'private-lease' not in r.text
    assert c.get(url,params={'state':'invalid'},headers=admin).status_code==400
    for params in ({'limit':101},{'before':0},{'group':'bad'}):assert c.get(url,params=params,headers=admin).status_code==422


def test_group_details_cancel_and_retry(setup):
    c,_,q,job,group,admin,_=setup
    url='/api/operations'
    data=c.get(url+'/groups/'+group,headers=admin).json()
    assert data['group']['total']==2 and data['callbacks']['finally']['state']=='callback_waiting'
    assert c.post(url+'/groups/'+group+'/cancel',headers=admin).json()=={'cancelled':2}
    data=c.get(url+'/groups/'+group,headers=admin).json()
    assert data['group']['cancelled']==2 and data['callbacks']['finally']['state']=='pending'
    assert c.post(url+f'/queues/{job}/retry',headers=admin).json()=={'status':'pending'}
    assert c.post(url+f'/queues/{job}/retry',headers=admin).status_code==409
    assert c.get(url+'/groups/'+'f'*32,headers=admin).status_code==404
    assert c.post(url+'/groups/'+'f'*32+'/cancel',headers=admin).status_code==404


def test_dashboard_static_security_headers(setup):
    c,*_=setup
    r=c.get('/api/operations');other=c.get('/api/operations')
    assert r.status_code==200 and r.headers['cache-control']=='no-store'
    csp=r.headers['content-security-policy']
    assert "frame-ancestors 'none'" in csp and "connect-src 'self'" in csp
    assert r.headers['content-security-policy']!=other.headers['content-security-policy']
    assert 'private-payload' not in r.text and 'localStorage' not in r.text
    assert '<script nonce="'+csp.split("'nonce-")[1].split("'")[0]+'">' in r.text
