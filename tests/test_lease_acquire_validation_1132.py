import pytest
from unittest.mock import Mock
from pyweb.distributed import Leases
def test_invalid_acquisition_never_accesses_database():
    db=Mock()
    leases=Leases(db)
    for key,ttl in [("",10),("x",True),("x",86401),(None,10),("x",0)]:
        with pytest.raises(ValueError):leases.acquire(key,ttl)
    db.transaction.assert_not_called()
