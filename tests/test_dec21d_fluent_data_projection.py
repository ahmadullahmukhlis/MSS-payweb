from pyweb.fluent import Fluent

def test_keys():
    f=Fluent({'a':1,'b':None,'nested':{'x':2}})
    assert f.keys()==('a','b','nested')

def test_has_all():
    f=Fluent({'a':1,'b':None,'nested':{'x':2}})
    assert f.has_all('a','b')

def test_has_any():
    f=Fluent({'a':1,'b':None,'nested':{'x':2}})
    assert f.has_any('missing','b')

def test_get_path():
    f=Fluent({'a':1,'b':None,'nested':{'x':2}})
    assert f.get_path('nested.x')==2

def test_has_path():
    f=Fluent({'a':1,'b':None,'nested':{'x':2}})
    assert f.has_path('nested.x') and not f.has_path('nested.y')

def test_map_values():
    f=Fluent({'a':1,'b':None,'nested':{'x':2}})
    assert f.only('a').map_values(lambda v:v+1).get('a')==2

def test_filter():
    f=Fluent({'a':1,'b':None,'nested':{'x':2}})
    assert f.filter(lambda k,v:v is None).all()=={'b':None}

def test_rename():
    f=Fluent({'a':1,'b':None,'nested':{'x':2}})
    assert f.rename('a','c').get('c')==1

def test_unless():
    f=Fluent({'a':1,'b':None,'nested':{'x':2}})
    assert f.unless(False,lambda v:v.with_value('c',3)).get('c')==3

def test_partition():
    f=Fluent({'a':1,'b':None,'nested':{'x':2}})
    assert f.partition(lambda k,v:v is None)[0].all()=={'b':None}
