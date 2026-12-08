from .distributed import BroadcastBus

def assert_broadcast(bus,channel,after,expected):
    rows=bus.poll(channel,after=after,limit=100)
    if not rows:raise AssertionError("Expected broadcast was absent")
    if not any(row["payload"]==expected for row in rows):raise AssertionError("Expected payload was absent")
    return next(row["id"] for row in rows if row["payload"]==expected)

def assert_no_broadcast(bus,channel,after=0):
    if bus.poll(channel,after=after,limit=1):raise AssertionError("Unexpected broadcast")
