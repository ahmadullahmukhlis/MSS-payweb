from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

def retry_after(value, now=None, maximum=86400):
    if type(maximum) is not int or maximum<0: raise ValueError("Invalid maximum")
    if not isinstance(value,str) or len(value)>128: raise ValueError("Invalid header")
    value=value.strip()
    if value.isascii() and value.isdecimal(): return min(int(value),maximum)
    try: target=parsedate_to_datetime(value)
    except (ValueError,TypeError,OverflowError) as e: raise ValueError("Invalid date") from e
    now=now if now is not None else datetime.now(timezone.utc)
    if target.tzinfo is None or now.utcoffset() is None: raise ValueError("Timezone required")
    import math
    return min(maximum,max(0,math.ceil((target-now).total_seconds())))
