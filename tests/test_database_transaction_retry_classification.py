from sqlalchemy.exc import OperationalError
from pyweb.database_transaction_retry_classification import retryable_transaction_error
class Failure(Exception):
    sqlstate="40001"
def test_classification():
    assert retryable_transaction_error(OperationalError("statement",{},Failure()))
    assert not retryable_transaction_error(ValueError())
    assert not retryable_transaction_error(OperationalError("statement",{},Failure(),connection_invalidated=True))
