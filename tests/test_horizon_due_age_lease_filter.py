import pytest
from pyweb.horizon_due_age import due_age_histogram

def test_invalid_lease_filter():
    with pytest.raises(ValueError,match="lease filter"):
        due_age_histogram(None,"owner",["job"],lambda *args:True,claimable_only=1)
