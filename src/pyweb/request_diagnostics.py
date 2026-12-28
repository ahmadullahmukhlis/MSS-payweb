"""Opt-in request diagnostics. Only bounded metadata, never raw requests or SQL."""
from contextvars import ContextVar
from dataclasses import dataclass, field
import logging
import secrets
from threading import Lock
import time
from sqlalchemy import BigInteger, Boolean, Integer, String, delete, event, select
from sqlalchemy.orm import Mapped, mapped_column
from starlette.concurrency import run_in_threadpool
from .database import Model
from .watcher_hooks import muted, internal_sqlite_begin
from .log_context import ensure_request_id

METHODS = ('GET','HEAD','POST','PUT','PATCH','DELETE','OPTIONS','TRACE','CONNECT')


class RequestEntry(Model):
    __tablename__ = 'pyweb_request_entries'
    id: Mapped[int] = mapped_column(primary_key=True)
    request_id: Mapped[str] = mapped_column(String(32), unique=True)
    route: Mapped[str] = mapped_column(String(255))
    method: Mapped[str] = mapped_column(String(8))
    status: Mapped[int] = mapped_column(Integer)
    duration_ms: Mapped[int] = mapped_column(BigInteger)
    queries: Mapped[int] = mapped_column(Integer)
    incomplete: Mapped[bool] = mapped_column(Boolean)
    recorded: Mapped[int] = mapped_column(BigInteger, index=True)


@dataclass
class Counter:
    count: int = 0
    lock: Lock = field(default_factory=Lock)


class Diagnostics:
    def __init__(self, db, *, sample_percent=100,watchers=None):
        if type(sample_percent) is not int or not 1 <= sample_percent <= 100:
            raise ValueError('Sample percentage must be 1 to 100')
        self.db = db
        self.sample_percent = sample_percent
        self.watchers=watchers
        self.current = ContextVar('pyweb_diagnostics_counter', default=None)
        event.listen(db.engine, 'before_cursor_execute', self._query)

    def _query(self, conn, cursor, statement, parameters, context, executemany):
        counter = self.current.get()
        if counter is not None and not internal_sqlite_begin(conn, statement, context):
            with counter.lock:
                counter.count = min(1000000, counter.count + 1)

    def close(self):
        if event.contains(self.db.engine, 'before_cursor_execute', self._query):
            event.remove(self.db.engine, 'before_cursor_execute', self._query)

    def record(self, **data):
        with self.db.transaction() as s:
            s.add(RequestEntry(**data))

    def listing(self, *, before=None, limit=50, status=None, slow_ms=None):
        if type(limit) is not int or not 1 <= limit <= 100:
            raise ValueError('Invalid diagnostics page size')
        if before is not None and (type(before) is not int or not 1 <= before < 2**63):
            raise ValueError('Invalid diagnostics cursor')
        if status is not None and (type(status) is not int or not 100 <= status <= 599):
            raise ValueError('Invalid HTTP status')
        if slow_ms is not None and (type(slow_ms) is not int or not 0 <= slow_ms <= 3600000):
            raise ValueError('Invalid minimum duration')
        stmt = select(RequestEntry)
        if before is not None: stmt = stmt.where(RequestEntry.id < before)
        if status is not None: stmt = stmt.where(RequestEntry.status == status)
        if slow_ms is not None: stmt = stmt.where(RequestEntry.duration_ms >= slow_ms)
        with self.db.transaction() as s:
            rows = s.scalars(stmt.order_by(RequestEntry.id.desc()).limit(limit+1)).all()
            data = [{key:getattr(row,key) for key in ('id','request_id','route','method','status','duration_ms','queries','incomplete','recorded')} for row in rows[:limit]]
        return {'enabled':True,'entries':data,'next_before':data[-1]['id'] if len(rows)>limit else None}


def prune(db, days=7):
    if type(days) is not int or not 1 <= days <= 365:
        raise ValueError('Diagnostics retention must be 1 to 365 days')
    with db.transaction() as s:
        return s.execute(delete(RequestEntry).where(RequestEntry.recorded < int(time.time())-days*86400)).rowcount


class RequestDiagnosticsMiddleware:
    def __init__(self, app, diagnostics, *, exclude_prefixes=('/api/operations','/operations')):
        self.app, self.diagnostics = app, diagnostics
        self.exclude = tuple(exclude_prefixes)
        if any(not isinstance(p,str) or not p.startswith('/') or p.endswith('/') for p in self.exclude):
            raise ValueError('Expected absolute non-root exclusion prefixes')

    async def __call__(self, scope, receive, send):
        if scope['type'] != 'http' or any(scope['path']==p or scope['path'].startswith(p+'/') for p in self.exclude) or secrets.randbelow(100)>=self.diagnostics.sample_percent:
            return await self.app(scope,receive,send)
        request_id=ensure_request_id(scope)
        if self.diagnostics.watchers is not None:
            async with self.diagnostics.watchers.capture_async(request_id):
                return await self._recorded(scope,receive,send,request_id)
        return await self._recorded(scope,receive,send,request_id)

    async def _recorded(self,scope,receive,send,request_id):
        started = time.monotonic()
        counter = Counter()
        token = self.diagnostics.current.set(counter)
        status, complete = 500, False
        async def wrapped(message):
            nonlocal status, complete
            await send(message)
            if message['type']=='http.response.start': status=message['status']
            elif message['type']=='http.response.body' and not message.get('more_body',False): complete=True
        try:
            await self.app(scope,receive,wrapped)
        finally:
            self.diagnostics.current.reset(token)
            route = getattr(scope.get('route'),'path',None)
            route = route if isinstance(route,str) and len(route)<=255 else '<unmatched>'
            method = scope.get('method')
            with counter.lock: count=counter.count
            try:
                with muted():
                    await run_in_threadpool(self.diagnostics.record, request_id=request_id,
                    route=route, method=method if method in METHODS else 'OTHER',
                    status=status, duration_ms=max(0,int((time.monotonic()-started)*1000)),
                    queries=count, incomplete=not complete, recorded=int(time.time()))
            except Exception:
                # Diagnostics must not replace the original response or exception.
                logging.getLogger(__name__).warning('Request diagnostics write failed')

def diagnostic_window(start,end):
    if type(start) is not int or type(end) is not int or not 0<=start<end<2**63 or end-start>31*86400: raise ValueError('Invalid diagnostic window')
    return start,end

def diagnostic_window_statement(start,end,*,route=None):
    start,end=diagnostic_window(start,end)
    stmt=select(RequestEntry).where(RequestEntry.recorded>=start,RequestEntry.recorded<end)
    if route is not None:
        if not isinstance(route,str) or not route or len(route)>255: raise ValueError('Invalid route')
        stmt=stmt.where(RequestEntry.route==route)
    return stmt

def diagnostic_window_rows(db,start,end,*,limit=1000,route=None):
    if type(limit) is not int or not 1<=limit<=10000: raise ValueError('Invalid diagnostic budget')
    stmt=diagnostic_window_statement(start,end,route=route).order_by(RequestEntry.id).limit(limit+1)
    with db.transaction() as session:
        rows=session.scalars(stmt).all()
        if len(rows)>limit: raise ValueError('Diagnostic window exceeds budget')
        return tuple({'route':r.route,'status':r.status,'duration_ms':r.duration_ms,'queries':r.queries,'incomplete':r.incomplete} for r in rows)

def diagnostic_counts(rows):
    return {'requests':len(rows),'errors':sum(r['status']>=500 for r in rows),'incomplete':sum(bool(r['incomplete']) for r in rows)}

def diagnostic_latency(rows):
    values=sorted(r['duration_ms'] for r in rows)
    return {'mean_ms':sum(values)/len(values) if values else None,'max_ms':values[-1] if values else None,'p95_ms':values[(95*len(values)+99)//100-1] if values else None}

def diagnostic_query_summary(rows):
    values=[r['queries'] for r in rows]
    return {'total':sum(values),'max':max(values,default=0),'mean':sum(values)/len(values) if values else None}

def diagnostic_route_groups(rows):
    groups={}
    for row in rows: groups.setdefault(row['route'],[]).append(row)
    return {k:tuple(v) for k,v in groups.items()}

def diagnostic_route_summary(rows):
    return {k:{**diagnostic_counts(v),**diagnostic_latency(v),'query_summary':diagnostic_query_summary(v)} for k,v in diagnostic_route_groups(rows).items()}

def diagnostic_slow_routes(rows,*,threshold_ms=100):
    if type(threshold_ms) is not int or threshold_ms<0: raise ValueError('Invalid latency threshold')
    return tuple(sorted(k for k,v in diagnostic_route_summary(rows).items() if v['p95_ms']>=threshold_ms))

def diagnostic_window_report(db,start,end,*,limit=1000,route=None):
    rows=diagnostic_window_rows(db,start,end,limit=limit,route=route)
    return {'start':start,'end':end,**diagnostic_counts(rows),'routes':diagnostic_route_summary(rows)}
