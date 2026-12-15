from unittest.mock import Mock
import pytest
from pyweb.queue_callbacks import reconcile

@pytest.mark.parametrize("limit",[False,0,-1,1001,1.5])
def test_reconcile_budget(limit):
    db=Mock()
    with pytest.raises(ValueError,match="Invalid reconciliation limit"):
        reconcile(db,limit)
    db.transaction.assert_not_called()
