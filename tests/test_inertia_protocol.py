import json
from html.parser import HTMLParser
import pytest
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient
from pyweb.inertia import Inertia,lazy,optional,always,deferred,merge,deep_merge,local_url

class Page(HTMLParser):
    def handle_starttag(self,tag,attrs):
        if tag=='div' and dict(attrs).get('id')=='app':self.page=json.loads(dict(attrs)['data-page'])

@pytest.fixture
def setup():
    calls=[]
    def load(name,value):
        def run():calls.append(name);return value
        return run
    adapter=Inertia(version='v2',shared=lambda r:{'shared':lazy(load('shared',r.headers.get('X-Test-User','anonymous'))),'override':'shared'},encrypt_history=True)
    app=FastAPI()
    @app.get('/page')
    def page(r:Request):
        return adapter.render(r,'Page',{'normal':lazy(load('normal','<script>bad</script>')),'optional':optional(load('optional',4)),'always':always(load('always',True)),'late':deferred(load('late',5),'details'),'other':deferred(load('other',6),'details'),'override':'page','posts':merge([{'id':1}],match='id'),'news':merge([1],prepend=True),'tree':deep_merge({'child':[1]})},errors={'name':'Required'},clear_history=True)
    @app.post('/submit')
    def submit(r:Request):return adapter.redirect(r,'/page')
    @app.get('/jump')
    def jump(r:Request):return adapter.location(r,'/page')
    @app.get('/problem')
    def problem(r:Request):return adapter.render(r,'Error',{'status':403},status_code=403)
    with TestClient(app) as c:yield c,calls

def headers(**extra):return {'X-Inertia':'true',**extra}
def partial(only=None,**extra):
    h=headers(**{'X-Inertia-Partial-Component':'Page',**extra})
    if only is not None:h['X-Inertia-Partial-Data']=only
    return h

def test_initial_html_deferred_and_escaped(setup):
    c,calls=setup;r=c.get('/page');parser=Page();parser.feed(r.text);p=parser.page
    assert p['props']['normal']=='<script>bad</script>' and '<script>bad</script>' not in r.text
    assert p['deferredProps']=={'details':['late','other']} and 'optional' not in p['props']
    assert 'late' not in calls and 'other' not in calls and 'optional' not in calls
    assert p['encryptHistory'] and p['clearHistory'] and p['props']['override']=='page'
    assert r.headers['vary']=='X-Inertia' and r.headers['cache-control']=='no-store'

def test_partial_lazy_optional_always_and_error_props(setup):
    c,calls=setup;r=c.get('/page',headers=partial('optional,late',**{'X-Inertia-Partial-Except':'late,always,errors'}));p=r.json()
    assert p['props']=={'optional':4,'always':True,'errors':{'name':'Required'}}
    assert calls==['optional','always'] and 'deferredProps' not in p
    assert r.headers['x-inertia']=='true'

def test_deferred_group_reload_and_mismatch(setup):
    c,calls=setup;p=c.get('/page',headers=partial('late,other')).json()
    assert p['props']['late']==5 and p['props']['other']==6 and 'normal' not in calls
    p=c.get('/page',headers=headers(**{'X-Inertia-Partial-Component':'Different','X-Inertia-Partial-Data':'optional'})).json()
    assert 'optional' not in p['props'] and p['deferredProps']=={'details':['late','other']}

def test_merge_modes_and_reset(setup):
    c,_=setup;p=c.get('/page',headers=partial('posts,news,tree')).json()
    assert p['mergeProps']==['posts'] and p['prependProps']==['news'] and p['deepMergeProps']==['tree'] and p['matchPropsOn']==['posts.id']
    p=c.get('/page',headers=partial('posts,news',**{'X-Inertia-Reset':'posts'})).json()
    assert 'mergeProps' not in p and 'matchPropsOn' not in p and p['prependProps']==['news']
    assert 'mergeProps' not in c.get('/page',headers=headers()).json()

def test_shared_request_isolation_and_version_gate(setup):
    c,calls=setup
    assert c.get('/page?tab=1',headers=headers(**{'X-Inertia-Version':'old'})).headers['x-inertia-location']=='/page?tab=1'
    assert calls==[]
    for user in ('one','two'):
        p=c.get('/page',headers=headers(**{'X-Test-User':user})).json();assert p['props']['shared']==user

def test_redirects_and_error_response(setup):
    c,_=setup
    assert c.post('/submit',follow_redirects=False).status_code==303
    assert c.get('/jump',headers=headers(),follow_redirects=False).status_code==409
    assert c.get('/jump',follow_redirects=False).status_code==302
    assert c.get('/problem',headers=headers()).status_code==403
    for value in ('//evil.test','/\\evil.test','/%2Fevil.test','/bad\r\nX:yes','javascript:alert(1)','https://evil.test'):
        with pytest.raises(ValueError):local_url(value)

def test_invalid_configuration_and_async_loader():
    async def load():return 1
    app=FastAPI();a=Inertia()
    @app.get('/')
    def root(r:Request):return a.render(r,'Page',{'value':lazy(load)})
    with TestClient(app) as c:
        with pytest.raises(TypeError,match='synchronous'):c.get('/')
    with pytest.raises(ValueError):Inertia(asset_url='//evil.test')
    with pytest.raises(ValueError):merge([],match='__proto__')


def test_starter_routes_and_all_asset_versioning(tmp_path):
    from pyweb.inertia_starter import install,mount_inertia
    target=install(tmp_path)
    assert 'Deferred' in (target/'src/app.jsx').read_text()
    assets=tmp_path/'public/inertia';assets.mkdir(parents=True);(assets/'app.js').write_text('// stub')
    (assets/'style.css').write_text('body{}')
    app=FastAPI();assert mount_inertia(app,assets)
    with TestClient(app) as c:
        p=c.get('/inertia',headers=headers()).json();version=p['version']
        assert p['deferredProps']=={'details':['details']} and p['props']['items'][0]['id']==1
        h=headers(**{'X-Inertia-Partial-Component':'Welcome','X-Inertia-Partial-Data':'items,nextPage'})
        p=c.get('/inertia?page=2',headers=h).json();assert p['mergeProps']==['items'] and p['props']['items'][0]['id']==3
        h['X-Inertia-Reset']='items';assert 'mergeProps' not in c.get('/inertia',headers=h).json()
        assert c.get('/inertia/about',headers=headers()).json()['component']=='About'
        assert c.get('/inertia-assets/app.js').status_code==200
    (assets/'style.css').write_text('body{margin:0}')
    app=FastAPI();assert mount_inertia(app,assets)
    with TestClient(app) as c:assert c.get('/inertia',headers=headers(**{'X-Inertia-Version':version})).status_code==409
