from .distributed import BroadcastBus

def assert_broadcast(bus,channel,after,expected):
    rows=bus.poll(channel,after=after,limit=100)
    if not rows:raise AssertionError("Expected broadcast was absent")
    if not any(row["payload"]==expected for row in rows):raise AssertionError("Expected payload was absent")
    return next(row["id"] for row in rows if row["payload"]==expected)

def assert_no_broadcast(bus,channel,after=0):
    if bus.poll(channel,after=after,limit=1):raise AssertionError("Unexpected broadcast")

def broadcast_rows(bus,channel,after=0,limit=100):
    if type(limit) is not int or not 1<=limit<=100:raise ValueError("Invalid poll limit")
    return tuple(bus.poll(channel,after=after,limit=limit))

def broadcast_payloads(bus,channel,after=0,limit=100):
    return tuple(row["payload"] for row in broadcast_rows(bus,channel,after,limit))

def broadcast_ids(bus,channel,after=0,limit=100):
    return tuple(row["id"] for row in broadcast_rows(bus,channel,after,limit))

def assert_broadcast_sequence(bus,channel,expected,after=0):
    if not isinstance(expected,(list,tuple)) or len(expected)>=100:raise ValueError("Invalid expected sequence")
    if broadcast_payloads(bus,channel,after,len(expected)+1)!=tuple(expected):raise AssertionError("Unexpected broadcast sequence")

def assert_broadcast_count(bus,channel,count,after=0):
    if type(count) is not int or not 0<=count<100:raise ValueError("Invalid count")
    if len(broadcast_rows(bus,channel,after,count+1))!=count:raise AssertionError("Unexpected broadcast count")

def assert_broadcast_matches(bus,channel,predicate,after=0):
    for row in broadcast_rows(bus,channel,after):
        if predicate(row["payload"]) is True:return row["id"]
    raise AssertionError("Matching broadcast absent")

def assert_no_matching_broadcast(bus,channel,predicate,after=0):
    rows=broadcast_rows(bus,channel,after)
    if len(rows)==100:raise AssertionError("Broadcast window may be truncated")
    if any(predicate(row["payload"]) is True for row in rows):raise AssertionError("Unexpected matching broadcast")

def assert_broadcast_order(bus,channel,expected,after=0):
    iterator=iter(broadcast_payloads(bus,channel,after))
    for payload in expected:
        if not any(actual==payload for actual in iterator):raise AssertionError("Unexpected broadcast order")

def broadcast_checkpoint(bus,channel,after=0):
    rows=broadcast_rows(bus,channel,after)
    if len(rows)==100:raise AssertionError("Checkpoint window may be truncated")
    return rows[-1]["id"] if rows else after

def assert_unique_broadcast_ids(bus,channel,after=0):
    ids=broadcast_ids(bus,channel,after)
    if len(ids)!=len(set(ids)):raise AssertionError("Duplicate broadcast identifiers")
