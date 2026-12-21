from pyweb.services import Cache

def test_add_many():
    c=Cache();c.put_many({'a':1,'b':2})
    assert c.add_many({'a':3,'c':4})=={'a':False,'c':True}

def test_replace_many():
    c=Cache();c.put_many({'a':1,'b':2})
    assert c.replace_many({'a':3,'x':9})=={'a':True,'x':False} and c.get('a')==3

def test_increment_many():
    c=Cache();c.put_many({'a':1,'b':2})
    assert c.increment_many({'a':2,'b':-1})=={'a':3,'b':1}

def test_decrement_many():
    c=Cache();c.put_many({'a':1,'b':2})
    assert c.decrement_many({'a':1})=={'a':0}

def test_remember_many():
    c=Cache();c.put_many({'a':1,'b':2})
    assert c.remember_many(['a','c'],lambda k:3)=={'a':1,'c':3}

def test_compare_and_swap_many():
    c=Cache();c.put_many({'a':1,'b':2})
    assert c.compare_and_swap_many({'a':(1,3),'b':(2,4)}) and c.get_many(['a','b'])=={'a':3,'b':4}

def test_rename():
    c=Cache();c.put_many({'a':1,'b':2})
    assert c.rename('a','c') and c.get('c')==1 and not c.has('a')

def test_copy():
    c=Cache();c.put_many({'a':1,'b':2})
    assert c.copy('a','c') and c.get('c')==1 and c.has('a')

def test_take_first():
    c=Cache();c.put_many({'a':1,'b':2})
    assert c.take_first(['x','b'])==('b',2) and not c.has('b')

def test_expiring_keys():
    c=Cache();c.put_many({'a':1,'b':2})
    assert c.expiring_keys(61)==('a','b')
