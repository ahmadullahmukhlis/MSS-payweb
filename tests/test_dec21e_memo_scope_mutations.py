from pyweb.cache_bounded_memoization_scope import MemoScope

def test_set():
    m=MemoScope(limit=4);m.remember('a',lambda:1)
    assert m.set('b',2)==2

def test_set_many():
    m=MemoScope(limit=4);m.remember('a',lambda:1)
    assert m.set_many({'b':2,'c':3})==2

def test_add():
    m=MemoScope(limit=4);m.remember('a',lambda:1)
    assert not m.add('a',4) and m.add('b',2)

def test_require():
    m=MemoScope(limit=4);m.remember('a',lambda:1)
    assert m.require('a')==1

def test_get_many():
    m=MemoScope(limit=4);m.remember('a',lambda:1)
    assert m.get_many(['a','b'])=={'a':1,'b':None}

def test_missing():
    m=MemoScope(limit=4);m.remember('a',lambda:1)
    assert m.missing(['a','b'])==('b',)

def test_compare_and_swap():
    m=MemoScope(limit=4);m.remember('a',lambda:1)
    assert m.compare_and_swap('a',1,3) and m.get('a')==3

def test_update():
    m=MemoScope(limit=4);m.remember('a',lambda:1)
    assert m.update('a',lambda v:v+1)==2

def test_count():
    m=MemoScope(limit=4);m.remember('a',lambda:1)
    assert m.count()==1

def test_is_full():
    m=MemoScope(limit=4);m.remember('a',lambda:1)
    assert not m.is_full()
