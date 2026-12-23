import pytest
from pyweb import package_asset_publish as m

def test_publish_relative():
    with pytest.raises(ValueError):m.publish_relative('../x')

def test_publish_selection():
    with pytest.raises(ValueError):m.publish_selection({'a':'x','b':'x'})

def test_publish_payloads():
    assert m.publish_payloads('pyweb',{'__init__.py':'init.txt'})['init.txt'] is not None

def test_publish_manifest():
    assert m.publish_manifest({'a':b'x'})['a']['bytes']==1

def test_publish_digest():
    assert m.publish_digest({'a':b'x'})!=m.publish_digest({'a':b'y'})

def test_publish_target(tmp_path):
    assert m.publish_target(tmp_path,'a/b')==tmp_path/'a/b'

def test_publish_plan(tmp_path):
    assert m.publish_plan(tmp_path,{'a':b'x'})['a']['state']=='missing'

def test_publish_assets(tmp_path):
    assert m.publish_assets(tmp_path,{'assets/a':b'x'})['created']==('assets/a',)
    assert m.publish_assets(tmp_path,{'assets/a':b'x'})['retained']==('assets/a',)

def test_publish_confirmed(tmp_path):
    with pytest.raises(ValueError):m.publish_confirmed(tmp_path,{'a':b'x'},expected='bad')

def test_publish_package(tmp_path):
    assert m.publish_package('pyweb',tmp_path,{'__init__.py':'init.txt'})['created']==('init.txt',)
