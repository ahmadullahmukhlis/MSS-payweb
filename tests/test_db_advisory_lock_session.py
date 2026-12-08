import pytest
from pyweb.db_advisory_lock_session import lock_key,try_transaction_lock

def test_keys():
    assert lock_key("orders","1")==lock_key("orders","1")
    assert lock_key("orders","1")!=lock_key("payments","1")
    assert -(2**63)<=lock_key("x","y")<2**63
    with pytest.raises(ValueError): lock_key("","x")
