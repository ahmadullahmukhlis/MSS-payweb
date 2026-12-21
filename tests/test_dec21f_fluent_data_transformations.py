from pyweb.fluent import Fluent

def test_map_keys():
    f=Fluent({'a':1,'b':2,'nested':{'x':3}})
    assert f.only('a').map_keys(str.upper).all()=={'A':1}

def test_update():
    f=Fluent({'a':1,'b':2,'nested':{'x':3}})
    assert f.update('a',lambda v:v+1).get('a')==2

def test_merge_recursive():
    f=Fluent({'a':1,'b':2,'nested':{'x':3}})
    assert f.merge_recursive({'nested':{'y':4}}).get('nested')=={'x':3,'y':4}

def test_diff():
    f=Fluent({'a':1,'b':2,'nested':{'x':3}})
    assert f.diff(f.with_value('a',4))['changed']==('a',)

def test_set_if_missing():
    f=Fluent({'a':1,'b':2,'nested':{'x':3}})
    assert f.set_if_missing('a',9).get('a')==1

def test_sorted_keys():
    f=Fluent({'a':1,'b':2,'nested':{'x':3}})
    assert f.sorted_keys(reverse=True).keys()==('nested','b','a')

def test_chunk():
    f=Fluent({'a':1,'b':2,'nested':{'x':3}})
    assert len(f.chunk(2))==2

def test_transform():
    f=Fluent({'a':1,'b':2,'nested':{'x':3}})
    assert f.transform(lambda v:{'count':len(v)}).get('count')==3

def test_validate():
    f=Fluent({'a':1,'b':2,'nested':{'x':3}})
    assert callable(f.validate)

def test_to_json():
    f=Fluent({'a':1,'b':2,'nested':{'x':3}})
    assert f.only('a').to_json()=='{"a":1}'
