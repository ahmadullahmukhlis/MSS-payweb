from sqlalchemy.exc import DBAPIError

def transaction_retry_reason(error,*,retry_lock_unavailable=False):
    if type(retry_lock_unavailable) is not bool:raise ValueError("Invalid retry policy")
    if not isinstance(error,DBAPIError) or error.connection_invalidated:return None
    original=error.orig
    code=getattr(original,"sqlstate",None) or getattr(original,"pgcode",None)
    if code=="40001":return "serialization_failure"
    if code=="40P01":return "deadlock"
    if retry_lock_unavailable and code=="55P03":return "lock_unavailable"
    return None

def retryable_transaction_error(error,*,retry_lock_unavailable=False):
    return transaction_retry_reason(error,retry_lock_unavailable=retry_lock_unavailable) is not None
