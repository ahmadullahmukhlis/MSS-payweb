from pyweb.services import Gate

def test_defined():
    gate=Gate()
    gate.define('read',lambda user: user=='admin')
    gate.define('write',lambda user: False)
    assert gate.defined('read') is True

def test_abilities():
    gate=Gate()
    gate.define('read',lambda user: user=='admin')
    gate.define('write',lambda user: False)
    assert gate.abilities()==('read','write')

def test_forget():
    gate=Gate()
    gate.define('read',lambda user: user=='admin')
    gate.define('write',lambda user: False)
    assert gate.forget('read') and not gate.defined('read')

def test_define_if():
    gate=Gate()
    gate.define('read',lambda user: user=='admin')
    gate.define('write',lambda user: False)
    assert gate.define_if('new',lambda u:True) and gate.allows('new','admin')

def test_denies():
    gate=Gate()
    gate.define('read',lambda user: user=='admin')
    gate.define('write',lambda user: False)
    assert gate.denies('write','admin')

def test_allows_none():
    gate=Gate()
    gate.define('read',lambda user: user=='admin')
    gate.define('write',lambda user: False)
    assert gate.allows_none(['write'],'admin')

def test_decisions():
    gate=Gate()
    gate.define('read',lambda user: user=='admin')
    gate.define('write',lambda user: False)
    assert gate.decisions(['read','write'],'admin')=={'read':True,'write':False}

def test_allowed_abilities():
    gate=Gate()
    gate.define('read',lambda user: user=='admin')
    gate.define('write',lambda user: False)
    assert gate.allowed_abilities(['read','write'],'admin')==('read',)

def test_denied_abilities():
    gate=Gate()
    gate.define('read',lambda user: user=='admin')
    gate.define('write',lambda user: False)
    assert gate.denied_abilities(['read','write'],'admin')==('write',)

def test_authorize_any():
    gate=Gate()
    gate.define('read',lambda user: user=='admin')
    gate.define('write',lambda user: False)
    assert gate.authorize_any(['read','write'],'admin') is None
