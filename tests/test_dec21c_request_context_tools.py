import pyweb.request_context as ctx

def test_keys():
    with ctx.isolated(a=1,b=None):
        assert ctx.keys()==('a','b')

def test_get_many():
    with ctx.isolated(a=1,b=None):
        assert ctx.get_many(['a','c'],0)=={'a':1,'c':0}

def test_require():
    with ctx.isolated(a=1,b=None):
        assert ctx.require('a')==1

def test_set_many():
    with ctx.isolated(a=1,b=None):
        ctx.set_many({'c':3}); assert ctx.get('c')==3

def test_set_if_missing():
    with ctx.isolated(a=1,b=None):
        assert ctx.set_if_missing('c',3) and not ctx.set_if_missing('a',2)

def test_pull():
    with ctx.isolated(a=1,b=None):
        assert ctx.pull('a')==1 and not ctx.contains('a')

def test_remove_many():
    with ctx.isolated(a=1,b=None):
        assert ctx.remove_many(['a','c'])==('a',)

def test_only():
    with ctx.isolated(a=1,b=None):
        assert ctx.only('b')=={'b':None}

def test_without():
    with ctx.isolated(a=1,b=None):
        assert ctx.without('b')=={'a':1}

def test_replace():
    with ctx.isolated(a=1,b=None):
        ctx.replace({'x':9}); assert ctx.snapshot()=={'x':9}
