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
