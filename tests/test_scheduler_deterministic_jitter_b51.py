import pytest
import hashlib
from pyweb.scheduler_deterministic_jitter import jittered_slot as jitter

def test_legacy():
    assert jitter('job',100,60)==100+int.from_bytes(hashlib.sha256(b'job:100').digest()[:8],'big')%60

def test_repeat():
    assert jitter('job',100,60,namespace='a')==jitter('job',100,60,namespace='a')

def test_range():
    assert all(i<=jitter('job',i,60,namespace='a')<i+60 for i in range(100))

def test_single():
    assert jitter('job',100,1,namespace='a')==100

def test_namespace_encoding():
    scope=b'a';raw=bytes([0])+len(scope).to_bytes(4,'big')+scope+b'job:100'
    assert jitter('job',100,60,namespace='a')==100+int.from_bytes(hashlib.sha256(raw).digest()[:8],'big')%60

def test_invalid_name():
    with pytest.raises(ValueError):jitter('',100,60)

def test_invalid_namespace():
    with pytest.raises(ValueError):jitter('job',100,60,namespace='')

def test_negative():
    with pytest.raises(ValueError):jitter('job',-1,60)

def test_boolean_window():
    with pytest.raises(ValueError):jitter('job',100,True)

def test_slot_cap():
    with pytest.raises(ValueError):jitter('job',2**63,60)
