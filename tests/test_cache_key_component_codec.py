from pyweb.cache_key_component_codec import *

def test_key_encode():
    assert key_encode(['a','b']) == 'WyJhIiwiYiJd'


def test_key_decode():
    assert key_decode(key_encode(['a','b'])) == ['a','b']


def test_key_extend():
    assert key_extend(key_encode(['a']),'b') == key_encode(['a','b'])


def test_key_parent():
    assert key_parent(key_encode(['a','b'])) == key_encode(['a'])


def test_key_depth():
    assert key_depth(key_encode(['a','b'])) == 2


def test_key_has_prefix():
    assert key_has_prefix(key_encode(['a','b']),['a']) == True


def test_key_digest():
    assert key_digest(['a']) == hashlib.sha256(key_encode(['a']).encode('ascii')).hexdigest()


def test_key_require_length():
    assert key_require_length(key_encode(['a']),64) == key_encode(['a'])


def test_key_leaf():
    assert key_leaf(key_encode(['a','b'])) == 'b'


def test_key_replace_leaf():
    assert key_replace_leaf(key_encode(['a','b']),'c') == key_encode(['a','c'])
