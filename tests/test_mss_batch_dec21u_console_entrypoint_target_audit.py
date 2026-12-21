from pyweb import release_console_entrypoint_contract as m
from types import SimpleNamespace as S
import pytest
def lookup(name): return S(entry_points=[S(group='console_scripts',name='demo',value='demo.cli:main'),S(group='console_scripts',name='other',value='demo.tools:run')])

def test_entrypoint_count():
    assert m.entrypoint_count('x',lookup=lookup)==2

def test_entrypoint_exists():
    assert m.entrypoint_exists('x','demo',lookup=lookup)

def test_entrypoint_module():
    assert m.entrypoint_module('x','demo',lookup=lookup)=='demo.cli'

def test_entrypoint_callable():
    assert m.entrypoint_callable('x','demo',lookup=lookup)=='main'

def test_entrypoint_modules():
    assert m.entrypoint_modules('x',lookup=lookup)==('demo.cli','demo.tools')

def test_entrypoint_module_groups():
    assert m.entrypoint_module_groups('x',lookup=lookup)['demo.cli']==('demo',)

def test_entrypoint_mismatches():
    assert m.entrypoint_mismatches('x',{'demo':'demo.cli:other'},lookup=lookup)['demo']['actual']=='demo.cli:main'

def test_entrypoint_require_subset():
    assert 'demo' in m.entrypoint_require_subset('x',{'demo':'demo.cli:main'},lookup=lookup)

def test_entrypoint_target_collisions():
    assert m.entrypoint_target_collisions('x',lookup=lookup)=={}

def test_entrypoint_release_report():
    assert m.entrypoint_release_report('x',{'demo':'demo.cli:main'},lookup=lookup)['valid']
