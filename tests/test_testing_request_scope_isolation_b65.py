import pytest
from itertools import repeat
from pyweb.container import Container
from pyweb.testing_request_scope_isolation import assert_scoped_isolation as check,assert_scoped_dependencies as many
def setup():
    c=Container();c.scoped('a',lambda _:object());c.scoped('b',lambda _:object());return c

def test_contract_1():
    assert check(setup(),'a',nested=True)

def test_contract_2():
    assert many(setup(),['a','b'],nested=True)

def test_contract_3():
    c=setup();assert many(c,['a','b']) and not c.in_scope()

def test_contract_4():
    c=setup()
    with c.scope():
        old=c.resolve('a');assert check(c,'a',nested=True);assert c.resolve('a') is old

def test_contract_5():
    c=setup();c.singleton('global',lambda _:object())
    with pytest.raises(AssertionError):many(c,['a','global'])

def test_contract_6():
    c=setup();c.bind('transient',lambda _:object())
    with pytest.raises(AssertionError):check(c,'transient')

def test_contract_7():
    with pytest.raises(ValueError):many(setup(),['a','a'])

def test_contract_8():
    with pytest.raises(ValueError):many(setup(),repeat('a'))

def test_contract_9():
    with pytest.raises(ValueError):check(setup(),'a',nested=1)

def test_contract_10():
    c=setup()
    with pytest.raises(KeyError):many(c,['missing'])
    assert not c.in_scope()
