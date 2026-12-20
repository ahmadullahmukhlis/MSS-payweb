"""Compute differences without silently treating resets as negative traffic."""
def counter_delta(before,after,*,reset="reject",maximum=128):
    if reset not in ("reject","current") or type(maximum) is not int or not 1<=maximum<=10000: raise ValueError("Invalid counter policy")
    if not isinstance(before,dict) or not isinstance(after,dict) or before.keys()!=after.keys() or len(before)>maximum: raise ValueError("Incompatible counter inventory")
    for row in (before,after):
        if any(not isinstance(k,str) or not 1<=len(k)<=128 or type(v) is not int or not 0<=v<=2**63-1 for k,v in row.items()): raise ValueError("Invalid counter")
    resets=tuple(sorted(k for k in before if after[k]<before[k]))
    if resets and reset=="reject": raise ValueError("Counter reset detected")
    delta={k:after[k] if k in resets else after[k]-before[k] for k in sorted(before)}
    return {"delta":delta,"resets":resets,"total":sum(delta.values())}
