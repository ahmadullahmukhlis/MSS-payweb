import pytest
from pathlib import Path
from pyweb import installer_project_directory_guard as m

def test_project_name():
    with pytest.raises(ValueError):m.project_name('../bad')

def test_project_target(tmp_path):
    assert m.project_target(tmp_path,'demo')==tmp_path/'demo'

def test_project_target_status(tmp_path):
    assert m.project_target_status(tmp_path,'demo')=='available'

def test_project_relative_file():
    with pytest.raises(ValueError):m.project_relative_file('a/../x')

def test_project_payload_plan():
    with pytest.raises(ValueError):m.project_payload_plan({'a':b'x','a/b':b'y'})

def test_project_payload_manifest():
    assert m.project_payload_manifest({'main.py':b'x'})['main.py']['bytes']==1

def test_scaffold_project(tmp_path):
    path=m.scaffold_project(tmp_path,'demo',{'app/main.py':b'pass'});assert (path/'app/main.py').read_bytes()==b'pass'

def test_verify_project_payloads(tmp_path):
    root=m.scaffold_project(tmp_path,'demo',{'main.py':b'x'});assert m.verify_project_payloads(root,{'main.py':b'x'})=={'main.py':'matching'}

def test_project_payload_digest():
    assert len(m.project_payload_digest({'main.py':b'x'}))==64

def test_scaffold_confirmed_project(tmp_path):
    with pytest.raises(ValueError):m.scaffold_confirmed_project(tmp_path,'demo',{'main.py':b'x'},expected='bad')
