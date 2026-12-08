import pytest
from pyweb.database import Database
from pyweb.database_transaction_readonly import readonly_transaction

def test_unsupported():
    with pytest.raises(NotImplementedError):
        with readonly_transaction(Database("sqlite://")):pass
