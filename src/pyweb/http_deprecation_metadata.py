from datetime import datetime,timezone
from email.utils import format_datetime
from urllib.parse import urlsplit
from math import floor

def deprecation_headers(*,deprecated_at,sunset_at=None,documentation_url=None):
    if not isinstance(deprecated_at,datetime) or deprecated_at.utcoffset() is None:raise ValueError("Aware datetime required")
    start=deprecated_at.astimezone(timezone.utc)
    headers={"Deprecation":"@"+str(floor(start.timestamp()))}
    if sunset_at is not None:
        if not isinstance(sunset_at,datetime) or sunset_at.utcoffset() is None or sunset_at.astimezone(timezone.utc)<start:raise ValueError("Invalid sunset")
        headers["Sunset"]=format_datetime(sunset_at.astimezone(timezone.utc).replace(microsecond=0),usegmt=True)
    if documentation_url is not None:
        if not isinstance(documentation_url,str) or not 1<=len(documentation_url)<=2048 or any(not 33<=ord(c)<127 or c in '<>"\\' for c in documentation_url):raise ValueError("Invalid documentation URL")
        try:
            parsed=urlsplit(documentation_url)
            port=parsed.port
            valid=parsed.scheme=="https" and bool(parsed.hostname) and parsed.username is None and parsed.password is None and (port is None or port>0)
        except ValueError:valid=False
        if not valid:raise ValueError("Invalid documentation URL")
        headers["Link"]='<'+documentation_url+'>; rel="deprecation"'
    return headers
