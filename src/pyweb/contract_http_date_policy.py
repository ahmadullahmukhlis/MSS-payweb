from datetime import datetime,timezone
from email.utils import format_datetime,parsedate_to_datetime
def http_date(timestamp):
    if type(timestamp) is not int:
        raise ValueError("Expected integer timestamp")
    return format_datetime(datetime.fromtimestamp(timestamp,timezone.utc),usegmt=True)
def parse_http_date(value):
    if not isinstance(value,str) or len(value)>128:
        raise ValueError("Invalid date")
    try:
        dt=parsedate_to_datetime(value)
        if dt.tzinfo is None:
            raise ValueError("Missing timezone")
        return int(dt.timestamp())
    except (TypeError,ValueError,OverflowError) as exc:
        raise ValueError("Invalid date") from exc
def canonical_http_date(value):
    return http_date(parse_http_date(value))
def modified_after(modified,conditional):
    if type(modified) is not int:
        raise ValueError("Invalid modification time")
    return modified>parse_http_date(conditional)
def date_age(value,now):
    if type(now) is not int:
        raise ValueError("Invalid time")
    return max(0,now-parse_http_date(value))
