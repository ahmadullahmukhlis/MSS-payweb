import pytest
from pyweb.browser_session_retention import prune_browser_sessions
from unittest.mock import Mock

@pytest.mark.parametrize("stamp",[True,-1,2**63])
def test_invalid_cutoff_never_queries_database(stamp):
    db=Mock()
    with pytest.raises(ValueError,match="Invalid cutoff"):
        prune_browser_sessions(db,now=stamp)
    db.transaction.assert_not_called()
