"""Combine compatible cumulative histogram snapshots without retaining samples."""
from itertools import islice
from math import isfinite,fsum
def merge_histograms(snapshots,*,maximum=128):
    if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError("Invalid limit")
    rows=list(islice(snapshots,maximum+1))
    if not rows or len(rows)>maximum: raise ValueError("Invalid inventory")
    bounds=None;counts=None;totals=[]
    for row in rows:
        if not isinstance(row,dict) or set(row)!={"bounds","cumulative_counts","count","sum_seconds"}: raise ValueError("Invalid snapshot")
        b,c,n,s=(row[k] for k in ("bounds","cumulative_counts","count","sum_seconds"))
        if not isinstance(b,list) or not 1<=len(b)<=100 or any(type(v) not in (int,float) or not isfinite(v) or v<=0 for v in b) or sorted(set(b))!=b: raise ValueError("Invalid bounds")
        if not isinstance(c,list) or len(c)!=len(b)+1 or any(type(v) is not int or v<0 for v in c) or sorted(c)!=c or type(n) is not int or n!=c[-1] or type(s) not in (int,float) or not isfinite(s) or s<0 or (n==0 and s!=0): raise ValueError("Invalid counts")
        if bounds is None: bounds=list(b);counts=[0]*len(c)
        if b!=bounds: raise ValueError("Incompatible bounds")
        counts=[x+y for x,y in zip(counts,c,strict=True)];totals.append(s)
    try: total=fsum(totals)
    except OverflowError: raise ValueError("Sum overflow") from None
    return {"bounds":bounds,"cumulative_counts":counts,"count":counts[-1],"sum_seconds":total}

def histogram_summary(snapshots,*,quantiles=(0.5,0.95,0.99),maximum=128):
    """Return bucket upper bounds, not interpolated exact quantiles."""
    from fractions import Fraction
    if isinstance(quantiles,(str,bytes)):raise ValueError("Invalid quantile inventory")
    values=list(islice(quantiles,101))
    if not 1<=len(values)<=100 or any(type(v) not in (int,float) or not isfinite(v) or not 0<v<=1 for v in values) or len(set(values))!=len(values):
        raise ValueError("Invalid quantiles")
    merged=merge_histograms(snapshots,maximum=maximum)
    counts=merged["cumulative_counts"]
    n=merged["count"]
    buckets=[counts[0]]+[b-a for a,b in zip(counts,counts[1:])]
    estimates=[]
    for q in values:
        upper=None
        if n:
            rank=Fraction(str(q))*n
            for bound,count in zip(merged["bounds"],counts):
                if count>=rank:
                    upper=bound
                    break
        estimates.append({"quantile":q,"upper_seconds":upper})
    return {**merged,"bucket_counts":buckets,"mean_seconds":merged["sum_seconds"]/n if n else None,"quantiles":estimates}
