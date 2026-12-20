def _intervals(intervals,start,end):
    if type(start) is not int or type(end) is not int or start>=end or not isinstance(intervals,(list,tuple)) or len(intervals)>10000:
        raise ValueError("Invalid observation window")
    clipped=[]
    for a,b in intervals:
        if type(a) is not int or type(b) is not int or a>=b:
            raise ValueError("Invalid outage")
        if max(a,start)<min(b,end):
            clipped.append((max(a,start),min(b,end)))
    merged=[]
    for a,b in sorted(clipped):
        if merged and a<=merged[-1][1]:
            merged[-1]=(merged[-1][0],max(b,merged[-1][1]))
        else:
            merged.append((a,b))
    return tuple(merged)

def outage_windows(intervals,start,end):
    return _intervals(intervals,start,end)

def downtime(intervals,start,end):
    return sum(b-a for a,b in _intervals(intervals,start,end))

def uptime(intervals,start,end):
    return end-start-downtime(intervals,start,end)

def availability(intervals,start,end):
    return uptime(intervals,start,end)/(end-start)

def outage_count(intervals,start,end):
    return len(_intervals(intervals,start,end))
