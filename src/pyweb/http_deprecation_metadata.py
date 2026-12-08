from datetime import datetime,timezone
from email.utils import format_datetime

def deprecation_headers(*,deprecated_at,sunset_at=None):
    if not isinstance(deprecated_at,datetime) or deprecated_at.utcoffset() is None:raise ValueError("Aware datetime required")
    headers={"Deprecation":"@"+str(int(deprecated_at.timestamp()))}
    if sunset_at is not None:
        if not isinstance(sunset_at,datetime) or sunset_at.utcoffset() is None or sunset_at<deprecated_at:raise ValueError("Invalid sunset")
        headers["Sunset"]=format_datetime(sunset_at.astimezone(timezone.utc),usegmt=True)
    return headers
