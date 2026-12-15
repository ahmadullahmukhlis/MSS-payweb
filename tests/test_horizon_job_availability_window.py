from pyweb.horizon_job_page import job_page
from pyweb.queue import Queue
import pytest
from unittest.mock import Mock

@pytest.mark.parametrize("cutoff",[-1,True,2**63,"123"])
def test_invalid_availability_cutoff(cutoff):
    q=Queue(Mock());q.register("test",lambda data:None)
    with pytest.raises(ValueError,match="cutoff"):
        job_page(q,1,["test"],lambda a,n:True,available_before=cutoff)
    q.db.transaction.assert_not_called()
