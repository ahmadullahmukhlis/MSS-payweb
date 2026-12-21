from pyweb.cache_json_codec import canonical_cache_bytes, cache_document_digest, cache_document_size, encode_versioned_document, decode_versioned_document, cache_document_fields, cache_document_merge, cache_document_remove, cache_document_matches, migrate_cache_document

def test_canonical_cache_bytes():
    assert canonical_cache_bytes({'b':2,'a':1})==b'{"a":1,"b":2}'


def test_cache_document_digest():
    assert cache_document_digest({'a':1,'b':2})==cache_document_digest({'b':2,'a':1})


def test_cache_document_size():
    assert cache_document_size({'a':1})==7


def test_encode_versioned_document():
    assert encode_versioned_document(1,2)==b'{"value":1,"version":2}'


def test_decode_versioned_document():
    assert decode_versioned_document(encode_versioned_document(1,2),2)==1


def test_cache_document_fields():
    assert cache_document_fields(b'{"a":1,"b":2}',['a'])=={'a':1}


def test_cache_document_merge():
    assert cache_document_merge(b'{"a":1}',{'a':2})==b'{"a":2}'


def test_cache_document_remove():
    assert cache_document_remove(b'{"a":1}', ['a'])==b'{}'


def test_cache_document_matches():
    assert cache_document_matches(b'{"a":1}',{'a':1})


def test_migrate_cache_document():
    assert decode_versioned_document(migrate_cache_document(encode_versioned_document(1,1),source=1,target=2,migrate=lambda v:v+1),2)==2
