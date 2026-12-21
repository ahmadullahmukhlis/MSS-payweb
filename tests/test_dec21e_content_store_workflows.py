from pyweb.storage_content_addressed import ContentStore

def test_put_json():
    d={}
    s=ContentStore(d.__setitem__,d.__getitem__)
    digest=s.put(b'abc')
    assert s.get(s.put_json({'a':1}))==b'{"a":1}'

def test_get_json():
    d={}
    s=ContentStore(d.__setitem__,d.__getitem__)
    digest=s.put(b'abc')
    assert s.get_json(s.put_json([1]))==[1]

def test_exists():
    d={}
    s=ContentStore(d.__setitem__,d.__getitem__)
    digest=s.put(b'abc')
    assert s.exists(digest)

def test_put_stream():
    d={}
    s=ContentStore(d.__setitem__,d.__getitem__)
    digest=s.put(b'abc')
    assert s.put_stream([b'a',b'bc'])==digest

def test_get_chunks():
    d={}
    s=ContentStore(d.__setitem__,d.__getitem__)
    digest=s.put(b'abc')
    assert list(s.get_chunks(digest,2))==[b'ab',b'c']

def test_put_text_many():
    d={}
    s=ContentStore(d.__setitem__,d.__getitem__)
    digest=s.put(b'abc')
    assert s.put_text_many(['abc'])==[digest]

def test_get_text_many():
    d={}
    s=ContentStore(d.__setitem__,d.__getitem__)
    digest=s.put(b'abc')
    assert s.get_text_many([digest])==['abc']

def test_verify_many():
    d={}
    s=ContentStore(d.__setitem__,d.__getitem__)
    digest=s.put(b'abc')
    assert s.verify_many([digest])=={digest:True}

def test_copy_many_to():
    d={}
    s=ContentStore(d.__setitem__,d.__getitem__)
    digest=s.put(b'abc')
    assert len(s.copy_many_to([digest],s))==1

def test_size():
    d={}
    s=ContentStore(d.__setitem__,d.__getitem__)
    digest=s.put(b'abc')
    assert s.size(digest)==3
