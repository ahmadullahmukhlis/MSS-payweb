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
