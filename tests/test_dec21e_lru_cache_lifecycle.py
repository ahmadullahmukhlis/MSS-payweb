from pyweb.cache_bounded_lru import BoundedLRU

def test_contains():
    c=BoundedLRU(2);c.put('a',1);c.put('b',2)
    assert c.contains('a')

def test_keys():
    c=BoundedLRU(2);c.put('a',1);c.put('b',2)
    assert c.keys()==('a','b')

def test_least_recent():
    c=BoundedLRU(2);c.put('a',1);c.put('b',2)
    assert c.least_recent()==('a',1)

def test_most_recent():
    c=BoundedLRU(2);c.put('a',1);c.put('b',2)
    assert c.most_recent()==('b',2)

def test_touch():
    c=BoundedLRU(2);c.put('a',1);c.put('b',2)
    assert c.touch('a') and c.keys()==('b','a')

def test_resize():
    c=BoundedLRU(2);c.put('a',1);c.put('b',2)
    assert c.resize(1)==(('a',1),)

def test_pop():
    c=BoundedLRU(2);c.put('a',1);c.put('b',2)
    assert c.pop('a')==1 and len(c)==1

def test_put_if_absent():
    c=BoundedLRU(2);c.put('a',1);c.put('b',2)
    assert c.put_if_absent('c',3)==(True,('a',1))

def test_get_many():
    c=BoundedLRU(2);c.put('a',1);c.put('b',2)
    assert c.get_many(['a','x'])=={'a':1,'x':None} and c.keys()==('b','a')

def test_delete_many():
    c=BoundedLRU(2);c.put('a',1);c.put('b',2)
    assert c.delete_many(['a','a','x'])==1
