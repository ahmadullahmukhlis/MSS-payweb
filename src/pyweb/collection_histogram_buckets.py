from bisect import bisect_right
from math import isfinite

def _edges(edges):
    e=tuple(edges)
    if any(not isfinite(x) for x in e) or any(a>=b for a,b in zip(e,e[1:])): raise ValueError('Invalid bucket edges')
    return e

def bucket_index(value,edges):
    if not isfinite(value): raise ValueError('Invalid observation')
    return bisect_right(_edges(edges),value)


def bucket_counts(values,edges):
    e=_edges(edges); result=[0]*(len(e)+1)
    for v in values: result[bucket_index(v,e)]+=1
    return result


def bucket_labels(edges):
    e=_edges(edges)
    return list(zip((None,)+e,e+(None,)))


def bucket_histogram(values,edges):
    e=_edges(edges)
    return dict(zip(bucket_labels(e),bucket_counts(values,e)))


def bucket_frequencies(values,edges):
    c=bucket_counts(values,edges); n=sum(c)
    return [x/n if n else 0.0 for x in c]


def bucket_cumulative(values,edges):
    from itertools import accumulate
    return list(accumulate(bucket_counts(values,edges)))


def bucket_mode(values,edges):
    e=_edges(edges); c=bucket_counts(values,e)
    return bucket_labels(e)[c.index(max(c))] if sum(c) else None


def bucket_nonempty(values,edges):
    return {k:v for k,v in bucket_histogram(values,edges).items() if v}


def bucket_groups(values,edges):
    e=_edges(edges); groups=[[] for _ in range(len(e)+1)]
    for v in values: groups[bucket_index(v,e)].append(v)
    return groups


def bucket_merge(left,right):
    a,b=list(left),list(right)
    if len(a)!=len(b) or any(type(x) is not int or x<0 for x in a+b): raise ValueError('Invalid counts')
    return [x+y for x,y in zip(a,b)]

def bucket_snapshot(edges,counts):
    from itertools import islice
    e=_edges(islice(edges,1001));c=tuple(islice(counts,1002))
    if len(e)>1000 or len(c)!=len(e)+1 or any(type(v) is not int or not 0<=v<2**63 for v in c):raise ValueError('Invalid snapshot')
    return {'edges':e,'counts':c}

def bucket_capture(values,edges,*,maximum=100000):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=1000000:raise ValueError('Invalid observation budget')
    e=tuple(islice(edges,1001));bucket_snapshot(e,[0]*(len(e)+1));counts=[0]*(len(e)+1)
    for i,v in enumerate(islice(values,maximum+1)):
        if i>=maximum:raise ValueError('Observation budget exceeded')
        if type(v) not in (int,float) or not isfinite(v):raise ValueError('Invalid observation')
        counts[bisect_right(e,v)]+=1
    return bucket_snapshot(e,counts)

def bucket_snapshot_total(snapshot):
    return sum(bucket_snapshot(**snapshot)['counts'])

def bucket_snapshot_distribution(snapshot):
    row=bucket_snapshot(**snapshot);n=sum(row['counts'])
    return tuple(v/n if n else 0.0 for v in row['counts'])

def bucket_snapshot_delta(before,after):
    a,b=bucket_snapshot(**before),bucket_snapshot(**after)
    if a['edges']!=b['edges'] or any(x>y for x,y in zip(a['counts'],b['counts'])):raise ValueError('Incompatible or reset snapshot')
    return bucket_snapshot(a['edges'],[y-x for x,y in zip(a['counts'],b['counts'])])

def bucket_snapshot_merge(*snapshots):
    if not snapshots or len(snapshots)>100:raise ValueError('Invalid snapshot batch')
    rows=[bucket_snapshot(**s) for s in snapshots];e=rows[0]['edges']
    if any(r['edges']!=e for r in rows):raise ValueError('Incompatible edges')
    return bucket_snapshot(e,[sum(v) for v in zip(*(r['counts'] for r in rows))])

def bucket_quantile_interval(snapshot,quantile):
    import math
    if type(quantile) not in (int,float) or not math.isfinite(quantile) or not 0<=quantile<=1:raise ValueError('Invalid quantile')
    row=bucket_snapshot(**snapshot);n=sum(row['counts'])
    if not n:return None
    rank=max(1,math.ceil(n*quantile));running=0
    for label,count in zip(bucket_labels(row['edges']),row['counts']):
        running+=count
        if running>=rank:return label

def bucket_snapshot_coarsen(snapshot,edges):
    row=bucket_snapshot(**snapshot);target=_edges(edges)
    if not set(target)<=set(row['edges']):raise ValueError('Cannot split an existing bucket')
    result=[0]*(len(target)+1)
    for i,count in enumerate(row['counts']):result[0 if i==0 else bisect_right(target,row['edges'][i-1])]+=count
    return bucket_snapshot(target,result)

def bucket_threshold_fraction(snapshot,threshold):
    row=bucket_snapshot(**snapshot)
    if threshold not in row['edges']:raise ValueError('Threshold must match an edge')
    n=sum(row['counts']);i=row['edges'].index(threshold)
    return sum(row['counts'][i+1:])/n if n else 0.0

def bucket_snapshot_report(snapshot):
    row=bucket_snapshot(**snapshot)
    return {'total':sum(row['counts']),'nonempty':sum(v>0 for v in row['counts']),'distribution':bucket_snapshot_distribution(row),'median_interval':bucket_quantile_interval(row,.5)}


def bucket_snapshot_compare(baseline, current):
    """Compare two independent histograms with identical bucket boundaries."""
    a, b = bucket_snapshot(**baseline), bucket_snapshot(**current)
    if a["edges"] != b["edges"]:
        raise ValueError("Incompatible edges")
    n, m = sum(a["counts"]), sum(b["counts"])
    pa = bucket_snapshot_distribution(a)
    pb = bucket_snapshot_distribution(b)
    rows = []
    for label, x, y, p, q in zip(bucket_labels(a["edges"]), a["counts"], b["counts"], pa, pb):
        rows.append({"interval": label, "baseline": x, "current": y,
                     "count_change": y - x, "baseline_share": p,
                     "current_share": q, "share_change": q - p if n and m else None})
    return {"baseline_total": n, "current_total": m, "total_change": m - n,
            "relative_total_change": (m - n) / n if n else None,
            "distribution_distance": sum(abs(x-y) for x,y in zip(pa,pb))/2 if n and m else None,
            "buckets": rows}
