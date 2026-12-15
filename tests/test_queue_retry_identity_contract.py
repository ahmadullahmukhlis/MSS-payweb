from unittest.mock import Mock
import pytest
from pyweb.queue import Queue

@pytest.mark.parametrize("identity",[True,0,-1,2**63,"1"])
def test_invalid_retry_identity(identity):
    q=Queue(Mock())
    with pytest.raises(ValueError,match="Invalid job identity"):
        q.retry(identity)
    q.db.transaction.assert_not_called()
