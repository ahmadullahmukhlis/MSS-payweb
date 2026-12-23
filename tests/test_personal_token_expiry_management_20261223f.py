import pytest
from pyweb import personal_token_retention as m

def test_token_retention_clock():
    assert m.token_retention_clock(10)==10

def test_token_retention_limit():
    with pytest.raises(ValueError):m.token_retention_limit(501)

def test_retention_owner():
    with pytest.raises(TypeError):m.retention_owner(None,{},'list')

def test_token_expiry_state():
    assert m.token_expiry_state(10,10)=='expired'

def test_token_expiry_summary():
    with pytest.raises(TypeError):m.token_expiry_summary(None,{})

def test_token_expiry_page():
    with pytest.raises(TypeError):m.token_expiry_page(None,{})

def test_prune_owner_tokens():
    with pytest.raises(TypeError):m.prune_owner_tokens(None,{})

def test_prune_owner_batches():
    with pytest.raises(ValueError):m.prune_owner_batches(None,{},max_batches=0)

def test_owner_expired_preview():
    with pytest.raises(TypeError):m.owner_expired_preview(None,{})

def test_retention_require_complete():
    with pytest.raises(RuntimeError):m.retention_require_complete({'more':True})
