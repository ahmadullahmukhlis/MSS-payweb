import pytest
from pyweb.database import Database
from pyweb.database_migration_transaction_lock import migration_lock
def test_unsupported():
    with pytest.raises(ValueError):
        with migration_lock(Database("sqlite://"),1):pass
