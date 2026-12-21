from pyweb.console import Console, Command
import pytest

class Example(Command):
    name='db:seed'
    aliases=('seed',)
    description='Seed database'
    def handle(self,args): return 0

@pytest.fixture
def c():
    console=Console(); console.register(Example()); return console

def test_canonical_name(c):
    assert c.canonical_name('seed') == 'db:seed'

def test_is_alias(c):
    assert c.is_alias('seed') is True

def test_command_count(c):
    assert c.command_count() == 1

def test_alias_count(c):
    assert c.alias_count() == 1

def test_namespace_commands(c):
    assert c.namespace_commands('db') == ('db:seed',)

def test_alias_catalog(c):
    assert c.alias_catalog() == {'seed':'db:seed'}

def test_description(c):
    assert c.description('seed') == 'Seed database'

def test_unregister_many(c):
    assert c.unregister_many(['seed','db:seed']) == 1

def test_clear(c):
    assert c.clear() == 1 and c.names() == ()

def test_call_many(c):
    assert c.call_many([('seed',()),('db:seed',())]) == (0,0)

def test_capture_batch(c):
    assert [r.code for r in c.capture_many([('seed',()),('db:seed',())])] == [0,0]
