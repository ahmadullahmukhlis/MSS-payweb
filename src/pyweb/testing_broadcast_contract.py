from .distributed import BroadcastBus

def broadcast_rows(bus,channel,after=0,limit=None,*,max_pages=10):
    if type(max_pages) is not int or not 1<=max_pages<=100:raise ValueError("Invalid page budget")
    if type(after) is not int or not 0<=after<2**63:raise ValueError("Invalid cursor")
    if limit is not None:
        if type(limit) is not int or not 1<=limit<=100:raise ValueError("Invalid poll limit")
        return tuple(bus.poll(channel,after=after,limit=limit))
    rows=[]
    for _ in range(max_pages):
        page=bus.poll(channel,after=after,limit=100)
        if len(page)>100:raise ValueError("Invalid broadcast page")
        for row in page:
            if type(row["id"]) is not int or not after<row["id"]<2**63:raise ValueError("Nonadvancing broadcast cursor")
            after=row["id"];rows.append(row)
        if len(page)<100:return rows
    if bus.poll(channel,after=after,limit=1):raise AssertionError("Broadcast page budget exceeded")
    return rows

def assert_broadcast(bus,channel,after,expected,*,max_pages=10):
    for row in broadcast_rows(bus,channel,after,max_pages=max_pages):
        if row["payload"]==expected:return row["id"]
    raise AssertionError("Expected payload was absent")

def assert_no_broadcast(bus,channel,after=0):
    if bus.poll(channel,after=after,limit=1):raise AssertionError("Unexpected broadcast")

def broadcast_payloads(bus,channel,after=0,limit=100):
    return tuple(row["payload"] for row in broadcast_rows(bus,channel,after,limit))

def broadcast_ids(bus,channel,after=0,limit=100):
    return tuple(row["id"] for row in broadcast_rows(bus,channel,after,limit))

def assert_broadcast_sequence(bus,channel,expected,after=0):
    if not isinstance(expected,(list,tuple)) or len(expected)>=100:raise ValueError("Invalid expected sequence")
    if broadcast_payloads(bus,channel,after,len(expected)+1)!=tuple(expected):raise AssertionError("Unexpected broadcast sequence")

def assert_broadcast_count(bus,channel,count,after=0,*,max_pages=10):
    if type(count) is not int or count<0:raise ValueError("Invalid count")
    rows=broadcast_rows(bus,channel,after,max_pages=max_pages)
    if len(rows)!=count:raise AssertionError("Unexpected broadcast count")
    return rows

def assert_broadcast_matches(bus,channel,predicate,after=0):
    for row in broadcast_rows(bus,channel,after,limit=100):
        if predicate(row["payload"]) is True:return row["id"]
    raise AssertionError("Matching broadcast absent")

def assert_no_matching_broadcast(bus,channel,predicate,after=0):
    rows=broadcast_rows(bus,channel,after,limit=100)
    if len(rows)==100:raise AssertionError("Broadcast window may be truncated")
    if any(predicate(row["payload"]) is True for row in rows):raise AssertionError("Unexpected matching broadcast")

def assert_broadcast_order(bus,channel,expected,after=0):
    iterator=iter(broadcast_payloads(bus,channel,after))
    for payload in expected:
        if not any(actual==payload for actual in iterator):raise AssertionError("Unexpected broadcast order")

def broadcast_checkpoint(bus,channel,after=0):
    rows=broadcast_rows(bus,channel,after,limit=100)
    if len(rows)==100:raise AssertionError("Checkpoint window may be truncated")
    return rows[-1]["id"] if rows else after

def assert_unique_broadcast_ids(bus,channel,after=0):
    ids=broadcast_ids(bus,channel,after)
    if len(ids)!=len(set(ids)):raise AssertionError("Duplicate broadcast identifiers")

def broadcast_complete_rows(bus,channel,after=0,*,max_pages=10):
    return tuple(broadcast_rows(bus,channel,after,max_pages=max_pages))

def broadcast_complete_payloads(bus,channel,after=0,*,max_pages=10):
    return tuple(v['payload'] for v in broadcast_complete_rows(bus,channel,after,max_pages=max_pages))

def broadcast_complete_ids(bus,channel,after=0,*,max_pages=10):
    return tuple(v['id'] for v in broadcast_complete_rows(bus,channel,after,max_pages=max_pages))

def assert_complete_sequence(bus,channel,expected,after=0,*,max_pages=10):
    if not isinstance(expected,(list,tuple)) or len(expected)>10000: raise ValueError('Invalid expected sequence')
    actual=broadcast_complete_payloads(bus,channel,after,max_pages=max_pages)
    if actual!=tuple(expected): raise AssertionError('Unexpected broadcast sequence')
    return actual

def assert_complete_absence(bus,channel,predicate,after=0,*,max_pages=10):
    from .orm_tools import sync_call
    if not callable(predicate): raise TypeError('Expected predicate')
    rows=broadcast_complete_rows(bus,channel,after,max_pages=max_pages)
    if any(sync_call(predicate,v['payload']) is True for v in rows): raise AssertionError('Unexpected matching broadcast')
    return True

def broadcast_complete_checkpoint(bus,channel,after=0,*,max_pages=10):
    rows=broadcast_complete_ids(bus,channel,after,max_pages=max_pages)
    return rows[-1] if rows else after

def broadcast_complete_matches(bus,channel,predicate,after=0,*,max_pages=10):
    from .orm_tools import sync_call
    if not callable(predicate): raise TypeError('Expected predicate')
    return tuple(v['id'] for v in broadcast_complete_rows(bus,channel,after,max_pages=max_pages) if sync_call(predicate,v['payload']) is True)

def assert_broadcast_match_count(bus,channel,predicate,count,after=0,*,max_pages=10):
    if type(count) is not int or count<0: raise ValueError('Invalid count')
    rows=broadcast_complete_matches(bus,channel,predicate,after,max_pages=max_pages)
    if len(rows)!=count: raise AssertionError('Unexpected matching count')
    return rows

def broadcast_channel_report(bus,channel,after=0,*,max_pages=10):
    rows=broadcast_complete_rows(bus,channel,after,max_pages=max_pages)
    return {'channel':channel,'count':len(rows),'first':rows[0]['id'] if rows else None,'last':rows[-1]['id'] if rows else None}

def broadcast_channels_report(bus,channels,*,max_pages=10):
    if not isinstance(channels,(list,tuple)) or not 1<=len(channels)<=100 or any(not isinstance(v,str) or not v for v in channels) or len(set(channels))!=len(channels): raise ValueError('Invalid channels')
    return {k:broadcast_channel_report(bus,k,max_pages=max_pages) for k in channels}
