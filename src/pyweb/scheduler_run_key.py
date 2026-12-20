import hashlib,json
from datetime import timezone
def scheduled_run_key(name,instant,*,namespace="default"):
    if any(not isinstance(v,str) or not v or len(v)>256 for v in (name,namespace)): raise ValueError("Invalid schedule identity")
    if instant.utcoffset() is None: raise ValueError("Timezone required")
    data=json.dumps([namespace,name,instant.astimezone(timezone.utc).isoformat()],ensure_ascii=True,separators=(",",":"))
    return hashlib.sha256(data.encode("ascii")).hexdigest()
