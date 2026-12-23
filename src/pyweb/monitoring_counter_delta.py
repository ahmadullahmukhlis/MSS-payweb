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

def counter_rates(before,after,seconds,**policy):
    from math import isfinite
    if type(seconds) not in (int,float) or not isfinite(seconds) or seconds<=0: raise ValueError("Invalid interval")
    report=counter_delta(before,after,**policy)
    return {k:v/seconds for k,v in report["delta"].items()}

def counter_interval(before,after,*,start,end,**policy):
    from math import isfinite
    if any(type(v) not in (int,float) or not isfinite(v) for v in (start,end)) or end<=start: raise ValueError("Invalid interval")
    return {**counter_delta(before,after,**policy),"seconds":end-start,"rates":counter_rates(before,after,end-start,**policy)}

def counter_series(snapshots,*,reset='reject',maximum=1000):
    from itertools import islice
    if type(maximum) is not int or not 2<=maximum<=10000: raise ValueError("Invalid budget")
    rows=tuple(islice(snapshots,maximum+1))
    if not 2<=len(rows)<=maximum: raise ValueError("Invalid inventory")
    return tuple(counter_interval(a[1],b[1],start=a[0],end=b[0],reset=reset) for a,b in zip(rows,rows[1:]))

def counter_series_total(snapshots,**options):
    from collections import Counter
    result=Counter()
    for row in counter_series(snapshots,**options): result.update(row["delta"])
    return dict(result)

def counter_series_rate(snapshots,**options):
    rows=counter_series(snapshots,**options)
    seconds=sum(r["seconds"] for r in rows)
    return {k:sum(r["delta"][k] for r in rows)/seconds for k in rows[0]["delta"]}

def counter_ratio(before,after,numerator,denominator,**options):
    d=counter_delta(before,after,**options)["delta"]
    if numerator not in d or denominator not in d: raise ValueError("Unknown counter")
    return d[numerator]/d[denominator] if d[denominator] else None

def counter_select(snapshot,keys):
    if not isinstance(keys,(list,tuple)) or len(set(keys))!=len(keys) or not set(keys)<=snapshot.keys(): raise ValueError("Invalid keys")
    counter_delta(snapshot,snapshot)
    return {k:snapshot[k] for k in keys}

def counter_require_no_resets(before,after):
    return counter_delta(before,after,reset="reject")

def counter_thresholds(before,after,thresholds,**policy):
    d=counter_delta(before,after,**policy)["delta"]
    if not isinstance(thresholds,dict) or not thresholds.keys()<=d.keys() or any(type(v) is not int or v<0 for v in thresholds.values()): raise ValueError("Invalid thresholds")
    return tuple(k for k,v in thresholds.items() if d[k]>v)

def counter_merge_snapshots(*snapshots):
    if not 1<=len(snapshots)<=100: raise ValueError("Invalid inventory")
    result={}
    for s in snapshots:
        counter_delta(s,s)
        for k,v in s.items(): result[k]=result.get(k,0)+v
    counter_delta(result,result)
    return result
