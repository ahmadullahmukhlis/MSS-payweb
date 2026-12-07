import json
import shutil
import pytest
from fastapi import FastAPI, Request, Response, Depends
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field
from markupsafe import Markup
from pyweb.inertia import Inertia
from pyweb.inertia_extras import once,scroll,SessionInertia
from pyweb.inertia_ssr import NodeRenderer
from pyweb.database import Database,Model
from pyweb.security import Sessions
from pyweb.auth import User
from pyweb.session_flash import SessionFlash


def test_once_cache_refresh_and_expiry():
    calls=[];app=FastAPI();adapter=Inertia()
    @app.get('/page')
    def page(r:Request,fresh:bool=False,expired:bool=False):
        return adapter.render(r,'Page',{'plans':once(lambda:calls.append(1) or ['Basic'],cache_key='catalog',fresh=fresh,expires_at=1 if expired else None)})
    h={'X-Inertia':'true','X-Inertia-Except-Once-Props':'catalog'}
    with TestClient(app) as c:
        assert c.get('/page',headers={'X-Inertia':'true'}).json()['props']=={'plans':['Basic']}
        p=c.get('/page',headers=h).json();assert p['props']=={} and p['onceProps']=={'catalog':{'prop':'plans','expiresAt':None}}
        assert len(calls)==1
        assert c.get('/page',headers={**h,'X-Inertia-Partial-Component':'Page','X-Inertia-Partial-Data':'plans'}).json()['props']['plans']==['Basic']
        assert c.get('/page?fresh=true',headers=h).json()['props']['plans']==['Basic']
        assert c.get('/page?expired=true',headers=h).json()['onceProps']['catalog']['expiresAt']==1
        assert len(calls)==4
        assert 'Basic' in c.get('/page',headers={'X-Inertia-Except-Once-Props':'catalog'}).text


def test_scroll_metadata_and_direction():
    app=FastAPI();adapter=Inertia()
    @app.get('/')
    def page(r:Request):return adapter.render(r,'Page',{'posts':scroll({'data':[{'id':3}]},current=2,previous=1,next=3,match='id',page_name='p')})
    with TestClient(app) as c:
        h={'X-Inertia':'true'};p=c.get('/',headers=h).json()
        assert p['scrollProps']['posts']=={'pageName':'p','currentPage':2,'previousPage':1,'nextPage':3}
        assert p['mergeProps']==['posts.data'] and p['matchPropsOn']==['posts.data.id']
        h.update({'X-Inertia-Partial-Component':'Page','X-Inertia-Partial-Data':'posts','X-Inertia-Infinite-Scroll-Merge-Intent':'prepend'})
        assert c.get('/',headers=h).json()['prependProps']==['posts.data']
        assert 'prependProps' not in c.get('/',headers={**h,'X-Inertia-Reset':'posts'}).json()
        assert c.get('/',headers={**h,'X-Inertia-Partial-Data':'other'}).json()['props']=={}
    with pytest.raises(ValueError):scroll([],current=0)


def test_ssr_trusted_markup_and_fallback():
    app=FastAPI();calls=[]
    def render(page):calls.append(page);return Markup('<h1>Rendered</h1>')
    a=Inertia(ssr=render);b=Inertia(ssr=lambda page:'<script>untrusted</script>')
    @app.get('/')
    def root(r:Request):return a.render(r,'Page')
    @app.get('/fallback')
    def fallback(r:Request):return b.render(r,'Page')
    with TestClient(app) as c:
        assert '<h1>Rendered</h1>' in c.get('/').text
        assert c.get('/',headers={'X-Inertia':'true'}).json()['component']=='Page' and len(calls)==1
        assert '<script>untrusted</script>' not in c.get('/fallback').text


@pytest.mark.skipif(shutil.which('node') is None,reason='Node unavailable')
def test_real_node_ssr(tmp_path):
    script=tmp_path/'render.mjs';script.write_text("let data='';for await(const chunk of process.stdin)data+=chunk;const page=JSON.parse(data);process.stdout.write('<h1>'+page.component+'</h1>');")
    renderer=NodeRenderer(script)
    assert renderer({'component':'Page'})==Markup('<h1>Page</h1>')


def test_session_validation_redirects_and_isolation(tmp_path):
    db=Database('sqlite:///'+str(tmp_path/'flash.db'));Model.metadata.create_all(db.engine)
    sessions=Sessions(db,secure=False);adapter=SessionInertia(SessionFlash(sessions),version='new',bags=('profile',))
    app=FastAPI();adapter.install_validation(app,{'/submit':'/form'})
    class Form(BaseModel):name:str=Field(min_length=3)
    @app.post('/login/{uid}')
    def login(uid:int,response:Response):
        with db.transaction() as s:
            user=User(email=f'{uid}@example.test',password_hash='test-only');s.add(user);s.flush()
            return {'csrf':sessions.create(s,user.id,response)}
    @app.post('/submit')
    def submit(r:Request,data:Form,user=Depends(sessions.current)):return adapter.redirect(r,'/form')
    @app.get('/form')
    @app.get('/other')
    def form(r:Request):return adapter.render(r,'Form')
    @app.post('/api')
    def api(data:Form):return {}
    try:
        with TestClient(app) as c, TestClient(app) as other:
            csrf=c.post('/login/1').json()['csrf'];other.post('/login/2')
            h={'X-Inertia':'true','X-CSRF-Token':csrf,'X-Inertia-Error-Bag':'profile'}
            assert c.post('/submit',json={'name':'x'},headers={**h,'X-CSRF-Token':'bad'},follow_redirects=False).status_code==403
            assert c.post('/submit',json={'name':'x'},headers={**h,'X-Inertia-Error-Bag':'unknown'},follow_redirects=False).status_code==400
            r=c.post('/submit',json={'name':'x'},headers=h,follow_redirects=False);assert r.status_code==303 and r.headers['location']=='/form'
            assert other.get('/form',headers=h).json()['props']['errors']=={}
            assert c.get('/other',headers=h).json()['props']['errors']=={}
            assert c.get('/form',headers={**h,'X-Inertia-Version':'old'}).status_code==409
            assert 'errors' not in c.get('/form',headers={**h,'Purpose':'prefetch'}).json()['props']
            assert 'errors' not in c.get('/form',headers={**h,'X-Inertia-Partial-Component':'Form'}).json()['props']
            assert c.get('/form',headers=h).json()['props']['errors']=={'profile':{'name':'Invalid or missing value.'}}
            assert c.get('/form',headers=h).json()['props']['errors']=={}
            assert c.post('/api',json={},headers=h).status_code==422
    finally:db.engine.dispose()


@pytest.mark.parametrize('kind,package,extension',[('vue','@inertiajs/vue3','vue'),('svelte','@inertiajs/svelte','svelte')])
def test_alternative_starter(tmp_path,kind,package,extension):
    from pyweb.inertia_starter import install
    target=install(tmp_path,kind)
    manifest=json.loads((target/'package.json').read_text())
    assert package in manifest['dependencies']
    assert 'createInertiaApp' in (target/'src/app.js').read_text()
    assert (target/f'src/Welcome.{extension}').is_file()
    assert 'Load more' in (target/f'src/Welcome.{extension}').read_text()
    with pytest.raises(FileExistsError):install(tmp_path,kind)


def test_unknown_starter_no_files(tmp_path):
    from pyweb.inertia_starter import install
    with pytest.raises(ValueError):install(tmp_path,'invalid')
    assert not (tmp_path/'inertia-demo').exists()
