import os,pytest
from pyweb import config_secret_file as m
@pytest.fixture
def root(tmp_path):
    (tmp_path/'token').write_text('secret\n')
    (tmp_path/'token').chmod(0o600)
    return tmp_path

def test_secret_names(root):
    assert m.secret_names(['token'])==('token',)

def test_secret_metadata(root):
    assert m.secret_metadata(root,'token')['mode']==0o600

def test_secret_metadata_inventory(root):
    assert m.secret_metadata_inventory(root,['token'])['token']['bytes']==7

def test_secret_readiness(root):
    assert m.secret_readiness(root,['token','missing'])=={'token':'ready','missing':'missing'}

def test_secret_require_ready(root):
    with pytest.raises(RuntimeError):m.secret_require_ready(root,['missing'])

def test_secret_mapping_policy(root):
    assert m.secret_mapping_policy({'API_TOKEN':'token'})=={'API_TOKEN':'token'}

def test_load_secret_mapping(root):
    assert m.load_secret_mapping(root,{'API_TOKEN':'token'})=={'API_TOKEN':'secret'}

def test_secret_config_overlay(root):
    with pytest.raises(ValueError):m.secret_config_overlay(root,{'API_TOKEN':'old'},{'API_TOKEN':'token'})

def test_secret_config_readiness(root):
    assert m.secret_config_readiness(root,{'API_TOKEN':'token'})=={'API_TOKEN':'ready'}

def test_secret_require_unchanged_metadata(root):
    expected=m.secret_metadata_inventory(root,['token'])
    assert m.secret_require_unchanged_metadata(root,expected)==expected
