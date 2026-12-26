"""Bounded, policy-gated correlation timelines over existing watchers."""
import re
from sqlalchemy import select
from .watchers import WatcherEntry
from .watcher_hooks import ACTIONS
from .orm_tools import sync_call

class TraceReader:
    def __init__(self, db, authorize):
        if not callable(authorize):
            raise TypeError("Authorization policy required")
        self.db, self.authorize = db, authorize

    def get(self, principal, correlation, *, limit=100, after=0):
        if not isinstance(correlation, str) or not re.fullmatch(r"[a-f0-9]{32}", correlation):
            raise ValueError("Invalid correlation")
        if type(limit) is not int or not 1 <= limit <= 500 or type(after) is not int or not 0<=after<2**63:
            raise ValueError("Invalid pagination")
        if principal is None or sync_call(self.authorize,principal,correlation) is not True:
            raise PermissionError("Trace access denied")
        stmt = (select(WatcherEntry).where(WatcherEntry.correlation == correlation,
                WatcherEntry.id > after).order_by(WatcherEntry.id).limit(limit + 1))
        with self.db.transaction() as session:
            rows = list(session.scalars(stmt))
            data = [{"id":r.id,"kind":r.kind,"action":r.action,"outcome":r.outcome,
                     "duration_ms":r.duration_ms,"status":r.status,"count":r.count,
                     "recorded":r.recorded} for r in rows[:limit]]
        return {"correlation":correlation,"events":data,
                "next_after":data[-1]["id"] if len(rows)>limit else None}

def trace_page_options(size,max_pages):
    if type(size) is not int or not 1<=size<=500 or type(max_pages) is not int or not 1<=max_pages<=100: raise ValueError('Invalid trace budget')
    return size,max_pages

def trace_pages(reader,principal,correlation,*,size=100,max_pages=10,after=0):
    trace_page_options(size,max_pages)
    if type(after) is not int or after<0: raise ValueError('Invalid cursor')
    for _ in range(max_pages):
        page=reader.get(principal,correlation,limit=size,after=after)
        yield page
        cursor=page['next_after']
        if cursor is None: return
        if type(cursor) is not int or cursor<=after: raise RuntimeError('Invalid trace continuation')
        after=cursor

def trace_collect(reader,principal,correlation,**options):
    events=[];cursor=None
    for page in trace_pages(reader,principal,correlation,**options):
        events.extend(page['events']);cursor=page['next_after']
    return {'correlation':correlation,'events':events,'next_after':cursor,'complete':cursor is None}

def trace_filter(events,*,kind=None,outcome=None,minimum_ms=0):
    if type(minimum_ms) is not int or minimum_ms<0: raise ValueError('Invalid duration')
    return [e for e in events if (kind is None or e['kind']==kind) and (outcome is None or e['outcome']==outcome) and e['duration_ms']>=minimum_ms]

def trace_filtered(reader,principal,correlation,*,kind=None,outcome=None,minimum_ms=0,**options):
    report=trace_collect(reader,principal,correlation,**options)
    return {**report,'events':trace_filter(report['events'],kind=kind,outcome=outcome,minimum_ms=minimum_ms)}

def trace_kind_counts(events):
    from collections import Counter
    return dict(Counter(e['kind'] for e in events))

def trace_duration_by_kind(events):
    result={}
    for event in events: result[event['kind']]=result.get(event['kind'],0)+event['duration_ms']
    return result

def trace_errors(events):
    return trace_filter(events,outcome='error')

def trace_require_complete(report):
    if report['next_after'] is not None or not report['complete']: raise RuntimeError('Trace page budget exhausted')
    return report

def trace_export_ndjson(reader,principal,correlation,**options):
    import json
    for page in trace_pages(reader,principal,correlation,**options):
        for event in page['events']: yield json.dumps({'correlation':correlation,**event},separators=(',',':'))+'\n'
        if page['next_after'] is None:return
    raise RuntimeError('Trace export page budget exhausted')


def trace_query_page(reader,principal,correlation,*,limit=100,after=0,kinds=None,
                     outcome=None,minimum_ms=0,start=None,end=None):
    """Filter at the database before pagination, not after collecting a page."""
    if not isinstance(reader,TraceReader):
        raise TypeError("Trace reader required")
    if not isinstance(correlation,str) or not re.fullmatch(r"[a-f0-9]{32}",correlation):
        raise ValueError("Invalid correlation")
    if (type(limit) is not int or not 1<=limit<=500 or type(after) is not int or not 0<=after<2**63
            or type(minimum_ms) is not int or not 0<=minimum_ms<=3600000
            or outcome not in (None,"ok","error")):
        raise ValueError("Invalid trace query")
    if kinds is not None and (not isinstance(kinds,(list,tuple)) or not 1<=len(kinds)<=len(ACTIONS)
        or any(not isinstance(k,str) or k not in ACTIONS for k in kinds) or len(set(kinds))!=len(kinds)):
        raise ValueError("Invalid trace kinds")
    if (any(v is not None and (type(v) is not int or not 0<=v<2**63) for v in (start,end))
            or start is not None and end is not None and start>=end):
        raise ValueError("Invalid trace window")
    if principal is None or sync_call(reader.authorize,principal,correlation) is not True:
        raise PermissionError("Trace access denied")
    stmt=select(WatcherEntry).where(WatcherEntry.correlation==correlation,
        WatcherEntry.id>after,WatcherEntry.duration_ms>=minimum_ms)
    if kinds is not None:stmt=stmt.where(WatcherEntry.kind.in_(tuple(kinds)))
    if outcome is not None:stmt=stmt.where(WatcherEntry.outcome==outcome)
    if start is not None:stmt=stmt.where(WatcherEntry.recorded>=start)
    if end is not None:stmt=stmt.where(WatcherEntry.recorded<end)
    with reader.db.transaction() as s:
        rows=list(s.scalars(stmt.order_by(WatcherEntry.id).limit(limit+1)))
        events=[{key:getattr(row,key) for key in ("id","kind","action","outcome","duration_ms",
            "status","count","recorded")} for row in rows[:limit]]
    return {"correlation":correlation,"events":events,
            "next_after":events[-1]["id"] if len(rows)>limit else None}


def trace_query_export(reader,principal,correlation,*,size=100,max_pages=10,after=0,**filters):
    """Stream selected metadata only; signal incomplete export on budget exhaustion."""
    import json
    trace_page_options(size,max_pages)
    if type(after) is not int or not 0<=after<2**63:raise ValueError("Invalid cursor")
    for _ in range(max_pages):
        page=trace_query_page(reader,principal,correlation,limit=size,after=after,**filters)
        for event in page["events"]:
            if event["id"]<=after:raise RuntimeError("Nonadvancing trace event")
            after=event["id"]
            yield json.dumps({"correlation":correlation,**event},separators=(",",":"),allow_nan=False)+"\n"
        cursor=page["next_after"]
        if cursor is None:return
        if not page["events"] or cursor!=after:raise RuntimeError("Nonadvancing trace page")
    raise RuntimeError("Trace export page budget exhausted")
