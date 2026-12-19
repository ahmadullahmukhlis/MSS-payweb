from .distributed import BroadcastBus

def broadcast_rows(bus,channel,after=0,*,max_pages=10):
    if type(max_pages) is not int or not 1<=max_pages<=100:raise ValueError("Invalid page budget")
    if type(after) is not int or not 0<=after<2**63:raise ValueError("Invalid cursor")
    rows=[]
    for _ in range(max_pages):
        page=bus.poll(channel,after=after,limit=100)
        for row in page:
            if type(row["id"]) is not int or row["id"]<=after:raise ValueError("Nonadvancing broadcast cursor")
            after=row["id"];rows.append(row)
        if len(page)<100:return rows
    if bus.poll(channel,after=after,limit=1):raise AssertionError("Broadcast page budget exceeded")
    return rows

def assert_broadcast(bus,channel,after,expected,*,max_pages=10):
    rows=broadcast_rows(bus,channel,after,max_pages=max_pages)
    for row in rows:
        if row["payload"]==expected:return row["id"]
    raise AssertionError("Expected payload was absent")

def assert_no_broadcast(bus,channel,after=0):
    if bus.poll(channel,after=after,limit=1):raise AssertionError("Unexpected broadcast")

def assert_broadcast_count(bus,channel,after=0,*,count,max_pages=10):
    if type(count) is not int or count<0:raise ValueError("Invalid count")
    rows=broadcast_rows(bus,channel,after,max_pages=max_pages)
    if len(rows)!=count:raise AssertionError("Unexpected broadcast count")
    return rows
