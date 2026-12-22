from pyweb.config_environment_overlay import *

def test_env_key():
    assert env_key('db.host','APP_') == 'APP_DB__HOST'


def test_env_lookup():
    assert env_lookup({'DB__HOST':'local'},'db.host') == 'local'


def test_env_present():
    assert env_present({'X':''},'x') == True


def test_env_required():
    assert env_required({'X':'a'},'x') == 'a'


def test_env_boolean():
    assert env_boolean('YES') == True


def test_env_integer():
    assert env_integer('-20') == -20


def test_env_list():
    assert env_list('a, b,,c') == ['a','b','c']


def test_env_overlay():
    assert env_overlay({'x':'a','y':'b'},{'X':'c'}) == {'x':'c','y':'b'}


def test_env_missing():
    assert env_missing({'X':'a'},['x','y']) == ['y']


def test_env_typed():
    assert env_typed({'X':'4'},{'x':int}) == {'x':4}
