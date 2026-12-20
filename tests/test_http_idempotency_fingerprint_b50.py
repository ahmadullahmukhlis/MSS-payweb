import pytest
from pyweb.http_idempotency_fingerprint import fingerprint
def f(body=None,**kw):
    opts=dict(principal='a');opts.update(kw)
    return fingerprint('POST','/orders',body,**opts)

def test_canonical():
    assert f({'a':1,'b':2})==f({'b':2,'a':1})

def test_principal():
    assert f()!=f(principal='b')

def test_query():
    assert f(query='a=1')!=f(query='a=2')

def test_empty_query():
    assert f(query='')!=f()

def test_invalid_keys():
    with pytest.raises(ValueError):f({1:'a'})

def test_nan():
    with pytest.raises(ValueError):f(float('nan'))

def test_tuple():
    with pytest.raises(ValueError):f((1,2))

def test_depth():
    v=[]
    for _ in range(66):v=[v]
    with pytest.raises(ValueError):f(v)

def test_control_query():
    with pytest.raises(ValueError):f(query='a'+chr(10))

def test_control_principal():
    with pytest.raises(ValueError):f(principal='a'+chr(0))
