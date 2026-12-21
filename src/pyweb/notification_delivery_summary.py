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
