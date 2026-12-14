from sqlalchemy.exc import DBAPIError
def retryable_transaction_error(error):
    if not isinstance(error,DBAPIError) or error.connection_invalidated:return False
    original=error.orig
    return getattr(original,"sqlstate",getattr(original,"pgcode",None)) in ("40001","40P01")
