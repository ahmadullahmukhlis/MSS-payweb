import json
import pytest
from pyweb.docker_addons import add_services


def frontend(root, dependency):
    path = root / 'frontend'
    path.mkdir()
    (path/'package.json').write_text(json.dumps({'devDependencies': {dependency: '1'}}))


@pytest.mark.parametrize('dependency,binary', [('vite','vite'),('@angular/cli','ng'),('next','next'),('nuxt','nuxt')])
def test_frontend_runner(tmp_path,dependency,binary):
    frontend(tmp_path,dependency)
    services = {'app': {'environment': {}}}
    add_services(tmp_path,services,app_port=8000,frontend=True,frontend_port=8124,mailpit=True)
    service = services['frontend']
    assert service['ports']==['127.0.0.1:8124:5173']
    assert service['volumes']==['./frontend:/frontend']
    assert service['environment']['PYWEB_API_URL']=='http://app:8000'
    assert service['depends_on']['app']['condition']=='service_healthy'
    assert 'exec ./node_modules/.bin/'+binary in service['command'][-1]
    assert 'npm ci' in service['command'][-1]
    assert '/api/health' in service['healthcheck']['test'][-1]
    assert services['mailpit']['ports']==['127.0.0.1:8025:8025']
    assert services['app']['environment']=={'MAIL_HOST':'mailpit','MAIL_PORT':'1025','MAIL_STARTTLS':'false'}


def test_optional_and_conflict_no_mutation(tmp_path):
    frontend(tmp_path,'vite')
    services={'app':{'environment':{}}}
    add_services(tmp_path,services,app_port=8000)
    assert set(services)=={'app'}
    for options in ({'frontend':True,'frontend_port':8000},{'mailpit':True,'mail_port':8000},
                    {'mailpit':True,'mail_port':80},{'frontend':True,'mailpit':True,'mail_port':5173}):
        with pytest.raises(ValueError):add_services(tmp_path,services,app_port=8000,**options)
        assert services=={'app':{'environment':{}}}


def test_missing_and_ambiguous_frontend(tmp_path):
    services={'app':{'environment':{}}}
    with pytest.raises(ValueError):add_services(tmp_path,services,app_port=8000,frontend=True)
    frontend(tmp_path,'vite')
    (tmp_path/'frontend/package.json').write_text('{"dependencies":{"vite":"1","next":"1"}}')
    with pytest.raises(ValueError):add_services(tmp_path,services,app_port=8000,frontend=True)
    assert set(services)=={'app'}
