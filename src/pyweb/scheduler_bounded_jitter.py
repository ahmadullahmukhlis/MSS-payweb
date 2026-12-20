import hashlib
from datetime import datetime,timedelta,timezone

def jittered_run(name,instant,maximum_seconds):
    if not isinstance(name,str) or not name or len(name)>256 or instant.utcoffset() is None or type(maximum_seconds) is not int or not 0<=maximum_seconds<=86400:
        raise ValueError("Invalid jitter parameters")
    instant=instant.astimezone(timezone.utc)
    digest=hashlib.sha256((name+"\\0"+instant.isoformat()).encode()).digest()
    offset=int.from_bytes(digest[:8],"big")%(maximum_seconds+1)
    return instant+timedelta(seconds=offset)
