import pytest
from pyweb.horizon_expired_leases import lease_page_validate
def test_id_bound():
    with pytest.raises(ValueError):lease_page_validate({"jobs":[{"id":2**63,"name":"x","attempts":1,"expired_seconds":1}],"next_after":None})
