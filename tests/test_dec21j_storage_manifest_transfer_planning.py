
from pyweb.storage_manifest_delta_report import manifest_inventory, manifest_bytes, manifest_digest, manifest_select, manifest_prefix, manifest_transfer_chunks, manifest_duplicate_content, manifest_require_unchanged, manifest_transfer_report, manifest_require_digest

def test_manifest_inventory():
    m={k:{'size':1,'sha256':'a'*64} for k in ('a','b')}
    assert manifest_inventory(m)==m


def test_manifest_bytes():
    m={k:{'size':1,'sha256':'a'*64} for k in ('a','b')}
    assert manifest_bytes(m)==2


def test_manifest_digest():
    m={k:{'size':1,'sha256':'a'*64} for k in ('a','b')}
    assert len(manifest_digest(m))==64


def test_manifest_select():
    m={k:{'size':1,'sha256':'a'*64} for k in ('a','b')}
    assert manifest_select(m,['a'])=={'a':m['a']}


def test_manifest_prefix():
    m={k:{'size':1,'sha256':'a'*64} for k in ('a','b')}
    assert manifest_prefix(m,'a')=={'a':m['a']}


def test_manifest_transfer_chunks():
    m={k:{'size':1,'sha256':'a'*64} for k in ('a','b')}
    assert manifest_transfer_chunks({},m,max_batch_bytes=1)==(('a',),('b',))


def test_manifest_duplicate_content():
    m={k:{'size':1,'sha256':'a'*64} for k in ('a','b')}
    assert manifest_duplicate_content(m)==(('a','b'),)


def test_manifest_require_unchanged():
    m={k:{'size':1,'sha256':'a'*64} for k in ('a','b')}
    assert manifest_require_unchanged(m,m,['a'])['unchanged']==('a','b')


def test_manifest_transfer_report():
    m={k:{'size':1,'sha256':'a'*64} for k in ('a','b')}
    assert manifest_transfer_report({},m,max_batch_bytes=1)['bytes']==(1,1)


def test_manifest_require_digest():
    m={k:{'size':1,'sha256':'a'*64} for k in ('a','b')}
    assert manifest_require_digest(m,manifest_digest(m))==m
