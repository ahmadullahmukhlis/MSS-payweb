from datetime import datetime,timezone
from email.utils import parsedate_to_datetime
import math

def retry_seconds(value,now):
    if type(now) is not int or not isinstance(value,str) or len(value)>128:
        raise ValueError("Invalid retry policy")
    if value.isascii() and value.isdecimal():
        return int(value)
    try:
        target=parsedate_to_datetime(value)
        if target.tzinfo is None:
            raise ValueError("Expected timezone")
        return max(0,math.ceil(target.timestamp()-now))
    except (TypeError,OverflowError,ValueError) as exc:
        raise ValueError("Invalid Retry-After") from exc

def capped_retry(value,now,cap):
    if type(cap) is not int or cap<0:
        raise ValueError("Invalid cap")
    return min(cap,retry_seconds(value,now))

def retry_timestamp(value,now):
    return now+retry_seconds(value,now)

def retry_due(value,received,now):
    if type(now) is not int:
        raise ValueError("Invalid timestamp")
    return now>=retry_timestamp(value,received)

def format_retry_seconds(seconds):
    if type(seconds) is not int or not 0<=seconds<2**63:
        raise ValueError("Invalid delay")
    return str(seconds)
