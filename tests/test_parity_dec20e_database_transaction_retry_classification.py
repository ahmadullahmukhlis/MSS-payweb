from sqlalchemy.exc import DBAPIError
from pyweb.database_transaction_retry_classification import transaction_retry_reason

def test_mysql_retry():
    error=DBAPIError("statement",{},Exception(1213,"deadlock"))
    assert transaction_retry_reason(error) is None
    assert transaction_retry_reason(error,mysql=True)=="deadlock"
    timeout=DBAPIError("statement",{},Exception(1205,"timeout"))
    assert transaction_retry_reason(timeout,mysql=True,retry_lock_unavailable=True)=="lock_unavailable"
