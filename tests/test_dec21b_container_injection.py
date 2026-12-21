from pyweb.container import Container

def test_resolve_or():
    c=Container()
    c.instance('a',1)
    assert c.resolve_or('absent',42)==42

def test_require_bound():
    c=Container()
    c.instance('a',1)
    assert c.require_bound('a') is c

def test_singleton_if():
    c=Container()
    c.instance('a',1)
    assert c.singleton_if('new',lambda _:3); assert c.resolve('new')==3

def test_scoped_if():
    c=Container()
    c.instance('a',1)
    assert c.scoped_if('new',lambda _:3); assert c.lifetime('new')=='scoped'

def test_transient():
    c=Container()
    c.instance('a',1)
    assert c.transient('new',lambda _:3).resolve('new')==3

def test_aliases():
    c=Container()
    c.instance('a',1)
    assert c.aliases('a',['x','y']).resolve('y')==1

def test_forget_instances():
    c=Container()
    c.instance('a',1)
    assert c.forget_instances(['a','missing'])==('a',)

def test_forget_scoped_many():
    c=Container()
    c.instance('a',1)
    assert c.forget_scoped_many(['a'])==()

def test_call():
    c=Container()
    c.instance('a',1)
    c.instance(int,7); assert c.call(lambda value=2: value,arguments={'value':4})==4

def test_build():
    c=Container()
    c.instance('a',1)
    class Item:
        def __init__(self,value:int): self.value=value
    c.instance(int,8); assert c.build(Item).value==8
