from pyweb.database import Database
from pyweb.database_transaction_callback_safety import verify_rollback
def test_rollback():
    assert verify_rollback(Database("sqlite://"))
