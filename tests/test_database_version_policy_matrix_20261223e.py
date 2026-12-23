import pytest
from pyweb import database_server_version_diagnostics as m
@pytest.fixture
def info():return {'dialect':'postgresql','driver':'psycopg','version':[16,2]}

def test_parse_version_text(info):
    assert m.parse_version_text('16.2')==(16,2)

def test_normalize_version_info(info):
    assert m.normalize_version_info(info)['version']==(16,2)

def test_version_policy(info):
    assert m.version_policy([16],drivers=['psycopg'])['drivers']==('psycopg',)

def test_version_policy_matrix(info):
    assert m.version_policy_matrix({'postgresql':{'minimum':[16]}})['postgresql']['minimum']==(16,)

def test_evaluate_version_policy(info):
    assert m.evaluate_version_policy(info,{'postgresql':{'minimum':[17]}})['reason']=='version'

def test_require_version_policy(info):
    with pytest.raises(RuntimeError):m.require_version_policy(info,{'sqlite':{'minimum':[3]}})

def test_database_policy_report(info):
    with pytest.raises(ValueError):m.database_policy_report({}, {'postgresql':{'minimum':[16]}})

def test_version_inventory_report(info):
    assert m.version_inventory_report({'db':info},{'postgresql':{'minimum':[16]}})['db']['compatible']

def test_version_inventory_changes(info):
    assert m.version_inventory_changes({'db':info},{'db':{**info,'version':[17]}})['changed']==('db',)

def test_require_database_policy_matrix(info):
    with pytest.raises(ValueError):m.require_database_policy_matrix({}, {'postgresql':{'minimum':[16]}})
