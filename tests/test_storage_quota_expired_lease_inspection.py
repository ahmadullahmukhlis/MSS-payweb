from itertools import repeat
import pytest
from pyweb.filesystem_storage_quota import StorageQuota,TimedQuotaReservations,quota_reservation_report,quota_reservation_size,quota_reduce_reservation

def test_expired_inspection():
    clock=[0]
    manager=TimedQuotaReservations(StorageQuota(10),clock=lambda:clock[0])
    token=manager.reserve(5,ttl=2)
    assert quota_reservation_report(manager,[token])=={token:5}
    clock[0]=2
    assert manager.reservation_count()==0
    with pytest.raises(KeyError):quota_reservation_size(manager,token)
    with pytest.raises(KeyError):quota_reduce_reservation(manager,token,1)
    with pytest.raises(KeyError):quota_reservation_report(manager,[token])
    with pytest.raises(ValueError):quota_reservation_report(manager,repeat(token))
