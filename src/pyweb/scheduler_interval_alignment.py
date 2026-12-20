from datetime import timedelta,timezone

def aligned_run(anchor,now,interval,*,inclusive=False):
    if anchor.utcoffset() is None or now.utcoffset() is None: raise ValueError("Timezone required")
    if not isinstance(interval,timedelta) or interval<=timedelta(0): raise ValueError("Invalid interval")
    anchor,now=anchor.astimezone(timezone.utc),now.astimezone(timezone.utc)
    if now<anchor: return anchor
    count,remainder=divmod(now-anchor,interval)
    return anchor+(count+(0 if inclusive and not remainder else 1))*interval
