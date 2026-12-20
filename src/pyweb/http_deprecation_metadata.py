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

def parse_deprecation(value):
    import re
    if not isinstance(value,str) or not re.fullmatch(r"@-?[0-9]{1,15}",value):raise ValueError("Invalid deprecation value")
    return datetime.fromtimestamp(int(value[1:]),timezone.utc)

def parse_sunset(value):
    from email.utils import parsedate_to_datetime
    if not isinstance(value,str) or len(value)>100:raise ValueError("Invalid sunset")
    stamp=parsedate_to_datetime(value)
    if stamp.utcoffset() is None:raise ValueError("Expected aware sunset")
    return stamp.astimezone(timezone.utc)

def lifecycle_state(now,deprecated_at,sunset_at=None):
    deprecation_headers(deprecated_at=deprecated_at,sunset_at=sunset_at)
    if not isinstance(now,datetime) or now.utcoffset() is None:raise ValueError("Aware clock required")
    if sunset_at is not None and now>=sunset_at:return "sunset"
    return "deprecated" if now>=deprecated_at else "active"

def seconds_until_sunset(now,sunset_at):
    if any(not isinstance(x,datetime) or x.utcoffset() is None for x in (now,sunset_at)):raise ValueError("Aware clock required")
    return max(0,(sunset_at-now).total_seconds())

def deprecation_link(url):
    from urllib.parse import urlsplit
    if not isinstance(url,str) or any(c.isspace() or c in "<>\\\"" or ord(c)<32 for c in url):raise ValueError("Invalid link")
    parts=urlsplit(url)
    if parts.scheme!="https" or not parts.hostname or parts.username is not None or parts.password is not None:raise ValueError("Expected HTTPS link")
    return f'<{url}>; rel="deprecation"'

def migration_headers(*,deprecated_at,sunset_at=None,documentation=None):
    headers=deprecation_headers(deprecated_at=deprecated_at,sunset_at=sunset_at)
    if documentation is not None:headers["Link"]=deprecation_link(documentation)
    return headers

def apply_deprecation(response,**options):
    for key,value in migration_headers(**options).items():
        if key=="Link" and response.headers.get("Link"):value=response.headers["Link"]+", "+value
        response.headers[key]=value
    return response

def deprecation_summary(now,deprecated_at,sunset_at=None):
    return {"state":lifecycle_state(now,deprecated_at,sunset_at),"deprecated_at":deprecated_at.isoformat(),"sunset_at":sunset_at.isoformat() if sunset_at else None,"seconds_remaining":seconds_until_sunset(now,sunset_at) if sunset_at else None}

def is_deprecated(now,deprecated_at,sunset_at=None):
    return lifecycle_state(now,deprecated_at,sunset_at)!="active"

def is_sunset(now,deprecated_at,sunset_at=None):
    return lifecycle_state(now,deprecated_at,sunset_at)=="sunset"
