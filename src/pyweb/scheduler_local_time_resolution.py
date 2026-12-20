from datetime import datetime,timezone
from zoneinfo import ZoneInfo

def resolve_local_time(local,zone,*,ambiguous="earliest"):
    if not isinstance(local,datetime) or local.tzinfo is not None or ambiguous not in ("earliest","latest","reject"):
        raise ValueError("Invalid local time policy")
    tz=ZoneInfo(zone)
    candidates=set()
    for fold in (0,1):
        instant=local.replace(tzinfo=tz,fold=fold).astimezone(timezone.utc)
        if instant.astimezone(tz).replace(tzinfo=None)==local:
            candidates.add(instant)
    if not candidates: raise ValueError("Nonexistent local time")
    if len(candidates)>1 and ambiguous=="reject": raise ValueError("Ambiguous local time")
    return max(candidates) if ambiguous=="latest" else min(candidates)
