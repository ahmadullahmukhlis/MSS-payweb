"""Opt-in psycopg 3 LISTEN/NOTIFY consumer using a dedicated connection.

The connection factory must return a new, exclusively owned psycopg connection.
Notifications are ephemeral and are not a durable queue.
"""
from contextlib import contextmanager
from math import isfinite
from .database_postgres_notification import notification_channel,notification_parse_envelope

def listener_channels(channels):
    if not isinstance(channels,(tuple,list)) or not 1<=len(channels)<=32:
        raise ValueError("Expected 1 to 32 channels")
    rows=tuple(notification_channel(c) for c in channels)
    if len(set(rows))!=len(rows): raise ValueError("Duplicate channel")
    return rows

def listener_poll_policy(timeout,maximum):
    if type(timeout) not in (int,float) or not isfinite(timeout) or not 0<timeout<=60 or type(maximum) is not int or not 1<=maximum<=1000:
        raise ValueError("Invalid poll limits")
    return float(timeout),maximum

def listener_notification(row,channels):
    if row.channel not in channels or type(row.pid) is not int or row.pid<1:
        raise ValueError("Unexpected notification")
    if not isinstance(row.payload,str) or len(row.payload.encode("utf-8"))>7900:
        raise ValueError("Invalid notification payload")
    return {"channel":row.channel,"pid":row.pid,"payload":row.payload}

class NotificationListener:
    def __init__(self,connect,channels):
        if not callable(connect): raise TypeError("Connection factory required")
        self.connect=connect
        self.channels=listener_channels(channels)
        self._connection=None
        self._polling=False

    def open(self):
        if self._connection is not None: raise RuntimeError("Listener already open")
        conn=self.connect()
        try:
            conn.autocommit=True
            for channel in self.channels:
                # The strict channel grammar excludes quotes and punctuation.
                conn.execute('LISTEN "'+channel+'"')
        except BaseException:
            conn.close()
            raise
        self._connection=conn
        return self

    def close(self):
        if self._polling: raise RuntimeError("Cannot close during poll")
        conn,self._connection=self._connection,None
        if conn is not None: conn.close()

    @contextmanager
    def session(self):
        self.open()
        try: yield self
        finally: self.close()

    def poll(self,*,timeout=1,maximum=100):
        timeout,maximum=listener_poll_policy(timeout,maximum)
        if self._connection is None or self._polling: raise RuntimeError("Listener unavailable")
        self._polling=True
        stream=None
        try:
            # psycopg 3.2+ supports timeout and stop_after.
            stream=self._connection.notifies(timeout=timeout,stop_after=maximum)
            rows=[]
            for row in stream:
                if len(rows)>=maximum: raise RuntimeError("Driver exceeded notification budget")
                rows.append(listener_notification(row,self.channels))
            return tuple(rows)
        finally:
            try:
                if stream is not None: stream.close()
            finally: self._polling=False

    def poll_events(self,routes,**limits):
        if not isinstance(routes,dict) or not routes or any(c not in self.channels for c in routes.values()):
            raise ValueError("Invalid event routing")
        events=[]
        for row in self.poll(**limits):
            event=notification_parse_envelope(row["payload"])
            if routes.get(event["event"])!=row["channel"]: raise ValueError("Unexpected event route")
            events.append({"channel":row["channel"],"pid":row["pid"],**event})
        return tuple(events)

    def dispatch(self,routes,handlers,**limits):
        from .orm_tools import sync_call
        if not isinstance(handlers,dict) or any(not callable(v) for v in handlers.values()): raise ValueError("Invalid event handlers")
        rows=self.poll_events(routes,**limits)
        if any((r["event"],r["version"]) not in handlers for r in rows): raise LookupError("Unknown event version")
        return tuple(sync_call(handlers[(r["event"],r["version"])],r["payload"]) for r in rows)

    def ready(self):
        return self._connection is not None and not self._connection.closed
