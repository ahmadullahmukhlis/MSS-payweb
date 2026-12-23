import pytest
from pyweb.envoy import Host,Task,Deployment
@pytest.fixture
def d():return Deployment({'web':Host('example.com','deploy')},[Task('check',('true',)),Task('release',('echo','ok'))])

def test_host_names(d):
    assert d.host_names()==('web',)

def test_task_names(d):
    assert d.task_names()==('check','release')

def test_select_hosts(d):
    assert list(d.select_hosts(['web']))==['web']

def test_select_tasks(d):
    assert d.select_tasks(['check'])[0].name=='check'

def test_plan(d):
    assert d.plan(['web'],['check'])[0][0:2]==('web','check')

def test_plan_digest(d):
    assert len(d.plan_digest(['web'],['check']))==64

def test_verify_plan(d):
    assert d.verify_plan(['web'],['check'],d.plan_digest(['web'],['check']))==d.plan(['web'],['check'])

def test_run_confirmed(d):
    from types import SimpleNamespace
    assert d.run_confirmed(['web'],['check'],expected=d.plan_digest(['web'],['check']),runner=lambda *a,**k:SimpleNamespace(returncode=0))==(('web','check',0),)

def test_with_task(d):
    from pyweb.envoy import Task
    assert d.with_task(Task('test',('true',))).task_names()[-1]=='test'

def test_without_task(d):
    assert d.without_task('release').task_names()==('check',)
