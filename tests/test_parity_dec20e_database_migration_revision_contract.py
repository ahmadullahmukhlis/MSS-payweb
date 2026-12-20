import pytest
from pyweb.database_migration_revision_contract import verify_revisions

def test_revision_input():
    with pytest.raises(ValueError):verify_revisions(None,"abc")
    with pytest.raises(ValueError):verify_revisions(None,["x"]*1001)
