from dataclasses import dataclass

@dataclass(frozen=True)
class ChannelResult:
    channel:str
    status:str
    def __post_init__(self):
        if not isinstance(self.channel,str) or not self.channel or self.status not in ("accepted","failed","deferred","skipped"):
            raise ValueError("Invalid channel result")

def delivery_summary(results):
    counts=dict.fromkeys(("accepted","failed","deferred","skipped"),0)
    for result in results:
        if not isinstance(result,ChannelResult): raise TypeError("Expected ChannelResult")
        counts[result.status]+=1
    return {"total":sum(counts.values()),**counts}


def channel_delivery_summary(results):
    """Aggregate delivery outcomes per channel in first-seen order."""
    from itertools import islice
    rows=tuple(islice(results,10001))
    if len(rows)>10000:raise ValueError("Too many delivery results")
    groups={}
    for result in rows:
        if not isinstance(result,ChannelResult):raise TypeError("Expected ChannelResult")
        groups.setdefault(result.channel,[]).append(result)
    return {channel:delivery_summary(group) for channel,group in groups.items()}

def validated_results(results):
    from itertools import islice
    rows=tuple(islice(results,10001))
    if len(rows)>10000 or any(not isinstance(r,ChannelResult) for r in rows): raise ValueError('Invalid result inventory')
    return rows

def select_status(results,status):
    if status not in ('accepted','failed','deferred','skipped'): raise ValueError('Invalid status')
    return tuple(r for r in validated_results(results) if r.status==status)

def select_channel(results,channel):
    if not isinstance(channel,str) or not channel: raise ValueError('Invalid channel')
    return tuple(r for r in validated_results(results) if r.channel==channel)

def retryable_channels(results):
    return tuple(dict.fromkeys(r.channel for r in validated_results(results) if r.status in ('failed','deferred')))

def acceptance_ratio(results):
    s=delivery_summary(validated_results(results))
    return s['accepted']/s['total'] if s['total'] else None

def delivery_complete(results):
    s=delivery_summary(validated_results(results))
    return bool(s['total']) and not (s['failed'] or s['deferred'] or s['skipped'])

def require_channels(results,channels):
    if not isinstance(channels,(tuple,list)) or len(channels)>1000 or any(not isinstance(c,str) or not c for c in channels): raise ValueError('Invalid required channels')
    accepted={r.channel for r in select_status(results,'accepted')}
    if not set(channels)<=accepted: raise RuntimeError('Required channels not accepted')
    return True

def delivery_documents(results):
    return tuple({'channel':r.channel,'status':r.status} for r in validated_results(results))

def parse_delivery_documents(documents):
    if not isinstance(documents,(tuple,list)) or len(documents)>10000 or any(not isinstance(r,dict) or set(r)!={'channel','status'} for r in documents): raise ValueError('Invalid result documents')
    return tuple(ChannelResult(**r) for r in documents)

def delivery_report(results):
    rows=validated_results(results)
    return {'summary':delivery_summary(rows),'channels':channel_delivery_summary(rows),'retryable':retryable_channels(rows),'acceptance_ratio':acceptance_ratio(rows)}

def delivery_index(results):
    rows=validated_results(results)
    result={r.channel:r for r in rows}
    if len(result)!=len(rows): raise ValueError("Duplicate channel result")
    return result

def delivery_pending(results,channels):
    if not isinstance(channels,(list,tuple)) or len(channels)>1000 or any(not isinstance(k,str) or not k for k in channels): raise ValueError("Invalid channels")
    index=delivery_index(results)
    return tuple(k for k in dict.fromkeys(channels) if k not in index)

def delivery_merge_retry(previous,retried):
    a,b=map(delivery_index,(previous,retried))
    if any(k not in a or a[k].status not in ("failed","deferred") for k in b): raise ValueError("Invalid retry")
    return tuple({**a,**b}.values())

def delivery_require_inventory(results,channels):
    if not isinstance(channels,(list,tuple)) or len(channels)>1000 or len(set(channels))!=len(channels): raise ValueError("Invalid channels")
    index=delivery_index(results)
    if set(channels)!=set(index): raise ValueError("Channel inventory mismatch")
    return tuple(index[k] for k in channels)

def delivery_required_report(results,channels):
    rows=delivery_require_inventory(results,channels)
    return {"ready":all(r.status=="accepted" for r in rows) and bool(rows),"unaccepted":tuple(r.channel for r in rows if r.status!="accepted")}

def delivery_failed_channels(results):
    return tuple(dict.fromkeys(r.channel for r in select_status(results,"failed")))

def delivery_deferred_channels(results):
    return tuple(dict.fromkeys(r.channel for r in select_status(results,"deferred")))

def delivery_retry_plan(results,*,allow_deferred=True):
    if type(allow_deferred) is not bool: raise ValueError("Invalid retry policy")
    rows=delivery_index(results)
    return tuple(k for k,v in rows.items() if v.status=="failed" or allow_deferred and v.status=="deferred")

def delivery_retry_report(previous,retried):
    rows=delivery_merge_retry(previous,retried)
    return {"outcomes":rows,"summary":delivery_summary(rows),"retryable":delivery_retry_plan(rows)}

def delivery_require_success_ratio(results,minimum):
    import math
    if type(minimum) not in (int,float) or not math.isfinite(minimum) or not 0<=minimum<=1: raise ValueError("Invalid minimum")
    ratio=acceptance_ratio(results)
    if ratio is None or ratio<minimum: raise RuntimeError("Delivery acceptance below target")
    return ratio
