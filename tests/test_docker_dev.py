import json
import os
import subprocess
from unittest.mock import Mock
import pytest
from pyweb.docker_dev import install,run,COMPOSE,DIRECTORY


@pytest.fixture
def project(tmp_path):
    root=tmp_path/'demo';root.mkdir()
    (root/'main.py').touch();(root/'.env').write_text('APP_KEY=private\n')
    wheel=tmp_path/'mss_pyweb-0.4.0a3-py3-none-any.whl';wheel.write_bytes(b'fixture wheel')
    return root,wheel


@pytest.mark.parametrize('database,driver', [('postgres','postgresql+psycopg'),('mysql','mysql+pymysql'),('sqlite','sqlite')])
def test_generated_stack(project,database,driver):
    root,wheel=project
    path=install(root,wheel,database=database,port=8123)
    config=json.loads(path.read_text());services=config['services'];app=services['app']
    assert app['ports']==['127.0.0.1:8123:8000'] and app['environment']['DATABASE_URL'].startswith(driver+':')
    assert 'ports' not in services['redis'] and 'private' not in path.read_text()
    assert ('db' in services)==(database!='sqlite')
    if database!='sqlite': assert 'ports' not in services['db'] and app['depends_on']['db']['condition']=='service_healthy'
    assert (root/DIRECTORY/wheel.name).read_bytes()==wheel.read_bytes()
    assert (root/DIRECTORY/'dev.env').stat().st_mode&0o777==0o600
    assert '!mss_pyweb-*.whl' in (root/DIRECTORY/'.dockerignore').read_text()
    assert 'APP_KEY=private' in (root/'.env').read_text()
    with pytest.raises(FileExistsError):install(root,wheel)


def test_invalid_input_no_files(project):
    root,wheel=project
    for options in ({'port':80},{'database':'unknown'}):
        with pytest.raises(ValueError):install(root,wheel,**options)
    with pytest.raises(ValueError):install(root,root/'main.py')
    assert not (root/COMPOSE).exists() and not (root/DIRECTORY).exists()


def test_init_failure_cleanup(project,monkeypatch):
    root,wheel=project
    def fail(*args):raise OSError('copy failed')
    monkeypatch.setattr('pyweb.docker_dev.shutil.copyfile',fail)
    with pytest.raises(OSError):install(root,wheel)
    assert not (root/COMPOSE).exists() and not (root/DIRECTORY).exists()


def test_commands_and_exit_codes(project,monkeypatch):
    root,wheel=project;install(root,wheel)
    monkeypatch.setattr('pyweb.docker_dev.shutil.which',lambda _: '/usr/bin/docker')
    call=Mock(return_value=subprocess.CompletedProcess([],7))
    monkeypatch.setattr('pyweb.docker_dev.subprocess.run',call)
    assert run(root,'up')==7
    assert call.call_args.args[0][-4:]==['up','--build','--detach','--wait']
    assert run(root,'down')==7 and call.call_args.args[0][-1]=='down'
    assert '-v' not in call.call_args.args[0]
    assert run(root,'migrate')==7 and call.call_args.args[0][-5:]==['exec','-T','app','pyweb','migrate']
    assert run(root,'exec',arguments=['echo','a;b'])==7 and call.call_args.args[0][-4:]==['exec','app','echo','a;b']
    assert call.call_args.kwargs=={'cwd':root,'check':False}
    with pytest.raises(ValueError):run(root,'exec')
    with pytest.raises(ValueError):run(root,'down',arguments=['-v'])


def test_missing_docker_and_uninitialized(project,monkeypatch):
    root,wheel=project
    with pytest.raises(ValueError,match='docker:init'):run(root,'status')
    install(root,wheel)
    monkeypatch.setattr('pyweb.docker_dev.shutil.which',lambda _:None)
    with pytest.raises(ValueError,match='Docker Engine'):run(root,'status')


def test_init_with_optional_services(project):
    root,wheel=project
    frontend=root/'frontend'
    frontend.mkdir()
    (frontend/'package.json').write_text('{"devDependencies":{"vite":"1"}}')
    path=install(root,wheel,frontend=True,mailpit=True,port=8123,frontend_port=8124,mail_port=8125)
    services=json.loads(path.read_text())['services']
    assert services['frontend']['ports']==['127.0.0.1:8124:5173']
    assert services['mailpit']['ports']==['127.0.0.1:8125:8025']
    assert services['app']['environment']['MAIL_HOST']=='mailpit'
