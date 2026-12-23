import os,pytest
from pathlib import Path
from unittest.mock import Mock
from pyweb import herd_environments as m
@pytest.fixture
def env(tmp_path):
    obj=object.__new__(m.Environments)
    obj.projects={'demo':Mock(root=tmp_path,port=8000)}
    v=tmp_path/'.venv';v.mkdir();(v/'pyvenv.cfg').write_text('home = /usr/bin')
    interpreter=v/('Scripts/python.exe' if os.name=='nt' else 'bin/python')
    interpreter.parent.mkdir();interpreter.touch()
    return obj

def test_environment_names(env):
    assert m.environment_names(env)==('demo',)

def test_environment_ready(env):
    assert m.environment_ready(env,'demo')

def test_environment_inventory(env):
    assert m.environment_inventory(env)['demo']['ready']

def test_environment_require_ready(env):
    assert m.environment_require_ready(env,['demo'])==('demo',)

def test_environment_test_selectors(env):
    with pytest.raises(ValueError):m.environment_test_selectors(['tests/../secret'])

def test_environment_test_command(env):
    assert m.environment_test_command(env,'demo',['tests/test_api.py'],fail_fast=True)[-2:]==['-x','tests/test_api.py']

def test_environment_test_selected(env):
    runner=Mock(return_value=Mock(returncode=0));assert m.environment_test_selected(env,'demo',runner=runner)==0

def test_environment_test_batch(env):
    assert m.environment_test_batch(env,['demo'],runner=Mock(return_value=Mock(returncode=0)))=={'demo':0}

def test_environment_test_report(env):
    assert m.environment_test_report({'demo':1})['failed']==('demo',)

def test_environment_require_tests(env):
    with pytest.raises(RuntimeError):m.environment_require_tests({'demo':1})
