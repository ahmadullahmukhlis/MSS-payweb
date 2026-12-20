from sqlalchemy.exc import DBAPIError

def transaction_retry_reason(error,*,retry_lock_unavailable=False, mysql=False):
    if type(mysql) is not bool:raise ValueError('Invalid MySQL policy')
    if type(retry_lock_unavailable) is not bool:raise ValueError("Invalid retry policy")
    if not isinstance(error,DBAPIError) or error.connection_invalidated:return None
    original=error.orig
    code=getattr(original,"sqlstate",None) or getattr(original,"pgcode",None)
    if mysql:
        args=getattr(original,"args",())
        number=args[0] if args else None
        if type(number) is int and number==1213:return "deadlock"
        if retry_lock_unavailable and type(number) is int and number==1205:return "lock_unavailable"
    if code=="40001":return "serialization_failure"
    if code=="40P01":return "deadlock"
    if retry_lock_unavailable and code=="55P03":return "lock_unavailable"
    return None

def retryable_transaction_error(error,*,retry_lock_unavailable=False):
    return transaction_retry_reason(error,retry_lock_unavailable=retry_lock_unavailable,mysql=mysql) is not None

def sqlstate(error):
    import re
    if not isinstance(error,DBAPIError):return None
    value=getattr(error.orig,"sqlstate",None) or getattr(error.orig,"pgcode",None)
    return value if isinstance(value,str) and re.fullmatch("[A-Z0-9]{5}",value) else None

def sqlstate_class(error):
    value=sqlstate(error)
    return value[:2] if value is not None else None

def serialization_failure(error):
    return sqlstate(error)=="40001"

def deadlock_failure(error):
    return sqlstate(error)=="40P01"

def integrity_failure(error):
    return sqlstate_class(error)=="23"

def connection_failure(error):
    return isinstance(error,DBAPIError) and (error.connection_invalidated or sqlstate_class(error)=="08")

def error_category(error):
    if connection_failure(error):return "connection"
    if serialization_failure(error):return "serialization"
    if deadlock_failure(error):return "deadlock"
    if integrity_failure(error):return "integrity"
    return "other"

def retry_decision(error,*,attempt,max_attempts):
    if type(attempt) is not int or type(max_attempts) is not int or not 1<=attempt<=max_attempts<=20:raise ValueError("Invalid attempts")
    eligible=retryable_transaction_error(error)
    return {"retry":eligible and attempt<max_attempts,"category":error_category(error),"remaining":max_attempts-attempt}

def retry_report(error):
    return {"sqlstate":sqlstate(error),"category":error_category(error),"retryable":retryable_transaction_error(error)}

def require_retryable(error):
    if not retryable_transaction_error(error):raise error
    return True
