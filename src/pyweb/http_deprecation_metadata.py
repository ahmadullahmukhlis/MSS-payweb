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
    instant=now.astimezone(timezone.utc)
    if sunset_at is not None and instant>=sunset_at.astimezone(timezone.utc):return "sunset"
    return "deprecated" if instant>=deprecated_at.astimezone(timezone.utc) else "active"

def seconds_until_sunset(now,sunset_at):
    if any(not isinstance(x,datetime) or x.utcoffset() is None for x in (now,sunset_at)):raise ValueError("Aware clock required")
    return max(0,(sunset_at.astimezone(timezone.utc)-now.astimezone(timezone.utc)).total_seconds())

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

def lifecycle_document(deprecated_at,sunset_at=None,documentation=None):
    deprecation_headers(deprecated_at=deprecated_at,sunset_at=sunset_at,documentation_url=documentation)
    return {"deprecated_at":deprecated_at.astimezone(timezone.utc).isoformat(),"sunset_at":sunset_at.astimezone(timezone.utc).isoformat() if sunset_at else None,"documentation":documentation}

def lifecycle_from_document(row):
    if not isinstance(row,dict) or set(row)!={"deprecated_at","sunset_at","documentation"}: raise ValueError("Invalid lifecycle document")
    values={"deprecated_at":datetime.fromisoformat(row["deprecated_at"]),"sunset_at":datetime.fromisoformat(row["sunset_at"]) if row["sunset_at"] is not None else None,"documentation":row["documentation"]}
    lifecycle_document(**values)
    return values

def lifecycle_inventory(rows):
    if not isinstance(rows,dict) or len(rows)>100 or any(not isinstance(k,str) or not k for k in rows): raise ValueError("Invalid lifecycle inventory")
    return {k:lifecycle_from_document(v) for k,v in rows.items()}

def lifecycle_states(rows,now):
    return {k:lifecycle_state(now,v["deprecated_at"],v["sunset_at"]) for k,v in lifecycle_inventory(rows).items()}

def lifecycle_counts(rows,now):
    from collections import Counter
    return dict(Counter(lifecycle_states(rows,now).values()))

def lifecycle_next_sunset(rows,now):
    inventory=lifecycle_inventory(rows)
    lifecycle_states(rows,now)
    return min((v["sunset_at"].astimezone(timezone.utc) for v in inventory.values() if v["sunset_at"] is not None and v["sunset_at"].astimezone(timezone.utc)>now.astimezone(timezone.utc)),default=None)

def lifecycle_require_active(now,deprecated_at,sunset_at=None):
    from fastapi import HTTPException
    if lifecycle_state(now,deprecated_at,sunset_at)=="sunset": raise HTTPException(410,"API version retired")
    return True

def lifecycle_response(response,document):
    return apply_deprecation(response,**lifecycle_from_document(document))

def lifecycle_guard(document,clock):
    from fastapi import HTTPException
    if not callable(clock): raise TypeError("Expected clock")
    policy=lifecycle_from_document(document)
    def dependency():
        return lifecycle_require_active(clock(),policy["deprecated_at"],policy["sunset_at"])
    return dependency

def lifecycle_headers_from_response(response):
    deprecated=response.headers.get("Deprecation")
    sunset=response.headers.get("Sunset")
    return {"deprecated_at":parse_deprecation(deprecated) if deprecated is not None else None,"sunset_at":parse_sunset(sunset) if sunset is not None else None}

def lifecycle_inventory_document(rows):
    return {k:lifecycle_document(**v) for k,v in lifecycle_inventory(rows).items()}

def lifecycle_inventory_digest(rows):
    import hashlib,json
    return hashlib.sha256(json.dumps(lifecycle_inventory_document(rows),sort_keys=True).encode()).hexdigest()

def lifecycle_inventory_verify(rows,digest):
    import hmac
    if not isinstance(digest,str) or not hmac.compare_digest(lifecycle_inventory_digest(rows),digest):raise ValueError('Lifecycle mismatch')
    return lifecycle_inventory_document(rows)

def lifecycle_retirement_plan(rows,now,*,within):
    from datetime import timedelta
    if not isinstance(within,timedelta) or within<timedelta(0) or now.utcoffset() is None:raise ValueError('Invalid horizon')
    return {k:v['sunset_at'] for k,v in lifecycle_inventory(rows).items() if v['sunset_at'] is not None and now.astimezone(timezone.utc)<=v['sunset_at'].astimezone(timezone.utc)<=now.astimezone(timezone.utc)+within}

def lifecycle_require_available(rows,names,now):
    states=lifecycle_states(rows,now)
    if not isinstance(names,(list,tuple)) or any(k not in states or states[k]=='sunset' for k in names):raise RuntimeError('API unavailable')
    return tuple(names)

def lifecycle_inventory_changes(before,after):
    a,b=map(lifecycle_inventory_document,(before,after))
    return {'added':tuple(sorted(b.keys()-a.keys())),'removed':tuple(sorted(a.keys()-b.keys())),'changed':tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}

def lifecycle_require_no_early_sunset(before,after):
    a,b=map(lifecycle_inventory,(before,after))
    if not a.keys()<=b.keys() or any(b[k]['sunset_at'] is not None and (v['sunset_at'] is None or b[k]['sunset_at']<v['sunset_at']) for k,v in a.items()):raise ValueError('Retirement accelerated')
    return lifecycle_inventory_document(after)

def lifecycle_route_response(response,rows,name):
    inventory=lifecycle_inventory_document(rows)
    if name not in inventory:raise LookupError('Unknown API')
    return lifecycle_response(response,inventory[name])

def lifecycle_route_guard(rows,name,clock):
    inventory=lifecycle_inventory_document(rows)
    if name not in inventory:raise LookupError('Unknown API')
    return lifecycle_guard(inventory[name],clock)

def lifecycle_release_report(rows,now,*,within):
    return {'states':lifecycle_states(rows,now),'counts':lifecycle_counts(rows,now),'retirements':lifecycle_retirement_plan(rows,now,within=within)}
