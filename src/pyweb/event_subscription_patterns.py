import re
def matches_subscription(pattern,event):
    if not isinstance(pattern,str) or not isinstance(event,str) or len(pattern)>256 or len(event)>256: raise ValueError("Invalid event pattern")
    parts=pattern.split(".")
    names=event.split(".")
    if any(not re.fullmatch(r"[A-Za-z0-9_-]+",p) for p in names): raise ValueError("Invalid event name")
    if any(p!="*" and not re.fullmatch(r"[A-Za-z0-9_-]+",p) for p in parts): raise ValueError("Invalid subscription")
    return len(parts)==len(names) and all(p=="*" or p==n for p,n in zip(parts,names))
