def _latencies(records):
    if not isinstance(records,(list,tuple)) or len(records)>10000:
        raise ValueError("Invalid records")
    values=[]
    for start,end in records:
        if type(start) is not int or type(end) is not int or not 0<=start<=end<2**63:
            raise ValueError("Invalid delivery timestamps")
        values.append(end-start)
    return tuple(values)
def delivery_latencies(records):
    return _latencies(records)
def average_delivery_latency(records):
    values=_latencies(records)
    return sum(values)/len(values) if values else None
def maximum_delivery_latency(records):
    return max(_latencies(records),default=None)
def delayed_delivery_count(records,threshold):
    if type(threshold) is not int or threshold<0:
        raise ValueError("Invalid threshold")
    return sum(v>threshold for v in _latencies(records))
def delivery_latency_range(records):
    values=_latencies(records)
    return max(values)-min(values) if values else None
