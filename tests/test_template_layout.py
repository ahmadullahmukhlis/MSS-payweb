import base64
import hashlib
import json
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from pyweb import Application, Router, Translator
from pyweb.scaffold import new_project, FRONTENDS
from pyweb.template_loader import template_files
from pyweb import scaffold

@pytest.mark.parametrize('kind', FRONTENDS)
def test_materialized_project(kind,tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path)
    root=new_project('example_app',kind)
    for name in ['app/controllers/__init__.py','app/resources/__init__.py','bootstrap/__init__.py','lang/en.json','lang/ps.json','lang/fa.json','storage/framework/sessions/.gitkeep','database/migrations/0005_oauth_grants.py','.github/workflows/test.yml','.env.example']:
        assert (root/name).is_file(),name
    assert (root/'.env').stat().st_mode & 0o777 == 0o600
    assert 'APP_KEY=\n' in (root/'.env.example').read_text()
    if kind not in ('html','api','spring-boot'):
        logo=(Path(scaffold.__file__).parent/'templates/livewire_starter/mss-logo.png').read_bytes()
        assert logo.startswith(b'\x89PNG\r\n\x1a\n')
        data_url='data:image/png;base64,'+base64.b64encode(logo).decode('ascii')
        for name,content in template_files('frontends',kind).items():
            expected=content.replace('__MSS_LOGO_DATA__',data_url)
            actual=(root/'frontend'/name).read_text()
            # Compare complete contents without dumping a huge inline image on failure.
            assert hashlib.sha256(actual.encode('utf-8')).hexdigest()==hashlib.sha256(expected.encode('utf-8')).hexdigest(),name
            assert '__MSS_LOGO_DATA__' not in actual,name
    assert json.loads((root/'lang/en.json').read_text())['welcome'] == 'Welcome, :name!'

def test_translation(tmp_path):
    (tmp_path/'en.json').write_text('{"greet":"Hello :name, :name!","required":"Required :field"}')
    (tmp_path/'ps.json').write_text('{"greet":"سلام :name"}')
    translator=Translator(tmp_path)
    assert translator.get('greet',locale='ps-AF',name='Ahmad')=='سلام Ahmad'
    assert translator.get('required',locale='ps-AF',field='email')=='Required email'
    assert translator.get('missing')=='missing'
    assert translator.get('greet',name=':field')=='Hello :field, :field!'
    with pytest.raises(ValueError):translator.get('greet',locale='../en')
    with pytest.raises(TypeError):translator.catalog('en')['greet']='unsafe'

def test_resource_routes():
    class Products:
        def index(self): return ['product']
        def show(self,id:int): return {'id':id}
    router=Router()
    router.resource('/products',Products(),only=['index','show'])
    app=Application(router)
    assert str(app.url_path_for('products.show',id=4))=='/products/4'
    with TestClient(app) as client:
        assert client.get('/products').json()==['product']
        assert client.get('/products/4').json()=={'id':4}
        assert client.post('/products').status_code==405
    with pytest.raises(ValueError):router.resource('/invalid',Products())

def test_template_loader_rejects_unknown():
    with pytest.raises(ValueError):template_files('frontends','../application')
