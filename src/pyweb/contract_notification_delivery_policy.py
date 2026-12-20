def _status(status):
    if type(status) is not int or not 100<=status<=599:
        raise ValueError("Invalid HTTP status")
    return status

def delivery_succeeded(status):
    return 200<=_status(status)<300

def delivery_retryable(status):
    return _status(status) in (408,425,429,500,502,503,504)

def delivery_permanent_failure(status):
    return not delivery_succeeded(status) and not delivery_retryable(status)

def delivery_outcome(status):
    return "sent" if delivery_succeeded(status) else "retry" if delivery_retryable(status) else "failed"

def retry_statuses(statuses):
    return tuple(s for s in statuses if delivery_retryable(s))
