from pyweb.cache_key_component_codec import *

def test_key_ancestors():
    assert key_ancestors(key_encode(["a","b"]))==(key_encode([]),key_encode(["a"]))

def test_key_relative():
    assert key_relative(key_encode(["a","b"]),["a"])==["b"]

def test_key_rebase():
    assert key_decode(key_rebase(key_encode(["a","b"]),["a"],["x"]))==["x","b"]

def test_key_common_prefix():
    assert key_decode(key_common_prefix([key_encode(["a","b"]),key_encode(["a","c"])]))==["a"]

def test_key_partition():
    assert key_partition(key_encode(["a"]),1)==0

def test_key_bounded_encode():
    assert key_bounded_encode(["a"])==key_encode(["a"])

def test_key_decode_bounded():
    assert key_decode_bounded(key_encode(["a"]))==["a"]

def test_key_scope():
    assert key_decode(key_scope("cache",["id"]))==["cache","id"]

def test_key_require_scope():
    assert key_require_scope(key_scope("cache",["id"]),"cache")==["id"]

def test_key_group_by_parent():
    assert key_group_by_parent([key_encode(["a","b"])])=={key_encode(["a"]):(key_encode(["a","b"]),)}
