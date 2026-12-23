import pytest
from pyweb import config_redacted_difference as m
@pytest.fixture
def data():return ({'db':{'host':'old','password':'secret'},'old':1},{'db':{'host':'new','password':'secret'},'new':2})

def test_config_path(data):
    assert m.config_path(['db','host'])==('db','host')

def test_config_paths(data):
    with pytest.raises(ValueError):m.config_paths([['db'],['db']])

def test_config_protected_changes(data):
    assert m.config_protected_changes(*data,[['db']])['changed']==(('db','host'),)

def test_config_require_protected_prefixes(data):
    with pytest.raises(ValueError):m.config_require_protected_prefixes(*data,[['db']])

def test_config_unapproved_changes(data):
    assert m.config_unapproved_changes(*data,[['db']])['changed']==()

def test_config_require_approved_changes(data):
    with pytest.raises(ValueError):m.config_require_approved_changes(*data,[['db']])

def test_config_drift_summary(data):
    assert m.config_drift_summary(*data)['total']==3

def test_config_drift_by_group(data):
    assert m.config_drift_by_group(*data)['db']['changed']==1

def test_config_require_drift_budget(data):
    with pytest.raises(ValueError):m.config_require_drift_budget(*data,2)

def test_config_required_path_report(data):
    assert m.config_required_path_report(data[0],[['db','host'],['new']])['missing']==(('new',),)
