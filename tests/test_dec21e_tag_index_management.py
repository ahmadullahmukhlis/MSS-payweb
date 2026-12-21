from pyweb.cache_key_tags_index import TagIndex

def test_tags():
    t=TagIndex();t.assign('a',['x','y']);t.assign('b',['x'])
    assert t.tags('a')==('x','y')

def test_all_tags():
    t=TagIndex();t.assign('a',['x','y']);t.assign('b',['x'])
    assert t.all_tags()==('x','y')

def test_has_tag():
    t=TagIndex();t.assign('a',['x','y']);t.assign('b',['x'])
    assert t.has_tag('x')

def test_key_count():
    t=TagIndex();t.assign('a',['x','y']);t.assign('b',['x'])
    assert t.key_count('x')==2

def test_add_tags():
    t=TagIndex();t.assign('a',['x','y']);t.assign('b',['x'])
    assert t.add_tags('b',['z']) is None and t.tags('b')==('x','z')

def test_remove_tag():
    t=TagIndex();t.assign('a',['x','y']);t.assign('b',['x'])
    assert t.remove_tag('a','y') and not t.has_tag('y')

def test_keys_all():
    t=TagIndex();t.assign('a',['x','y']);t.assign('b',['x'])
    assert t.keys_all(['x','y'])==('a',)

def test_keys_any():
    t=TagIndex();t.assign('a',['x','y']);t.assign('b',['x'])
    assert t.keys_any(['x','y'])==('a','b')

def test_invalidate_all():
    t=TagIndex();t.assign('a',['x','y']);t.assign('b',['x'])
    assert t.invalidate_all(['x','y'])==('a',) and t.keys('x')==('b',)

def test_clear():
    t=TagIndex();t.assign('a',['x','y']);t.assign('b',['x'])
    assert t.clear()==2 and t.all_tags()==()
