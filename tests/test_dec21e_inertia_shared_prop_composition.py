from pyweb.inertia_shared_prop_pipeline import SharedProps

def test_count():
    a=lambda r:{'name':'Ada'}
    b=lambda r:{'count':2}
    p=SharedProps([a])
    assert p.count()==1

def test_append():
    a=lambda r:{'name':'Ada'}
    b=lambda r:{'count':2}
    p=SharedProps([a])
    assert p.append(b)(None)=={'name':'Ada','count':2}

def test_prepend():
    a=lambda r:{'name':'Ada'}
    b=lambda r:{'count':2}
    p=SharedProps([a])
    assert tuple(p.prepend(b)(None))==('count','name')

def test_without():
    a=lambda r:{'name':'Ada'}
    b=lambda r:{'count':2}
    p=SharedProps([a])
    assert p.without(a)(None)=={}

def test_with_budget():
    a=lambda r:{'name':'Ada'}
    b=lambda r:{'count':2}
    p=SharedProps([a])
    assert p.with_budget(1).max_props==1

def test_when():
    a=lambda r:{'name':'Ada'}
    b=lambda r:{'count':2}
    p=SharedProps([a])
    assert p.when(lambda r:False,b)(None)=={'name':'Ada'}

def test_namespace():
    a=lambda r:{'name':'Ada'}
    b=lambda r:{'count':2}
    p=SharedProps([a])
    assert p.namespace('extra',b)(None)['extra']=={'count':2}

def test_only():
    a=lambda r:{'name':'Ada'}
    b=lambda r:{'count':2}
    p=SharedProps([a])
    assert p.only(None,['name'])=={'name':'Ada'}

def test_except_props():
    a=lambda r:{'name':'Ada'}
    b=lambda r:{'count':2}
    p=SharedProps([a])
    assert p.except_props(None,['name'])=={}

def test_require():
    a=lambda r:{'name':'Ada'}
    b=lambda r:{'count':2}
    p=SharedProps([a])
    assert p.require(None,'name')=={'name':'Ada'}
