"""Persistent privacy-preserving watcher events, flushed outside application transactions."""
from contextlib import contextmanager, asynccontextmanager
import logging
import re
import secrets
import time
from sqlalchemy import BigInteger, Boolean, Integer, String, delete, event, select
from sqlalchemy.orm import Mapped, mapped_column
from starlette.concurrency import run_in_threadpool
from .database import Model
from .watcher_hooks import ACTIONS, Buffer, CURRENT, muted, internal_sqlite_begin


class WatcherEntry(Model):
    __tablename__='pyweb_watcher_entries'
    id:Mapped[int]=mapped_column(primary_key=True)
    correlation:Mapped[str]=mapped_column(String(32),index=True)
    kind:Mapped[str]=mapped_column(String(16))
    action:Mapped[str]=mapped_column(String(16))
    outcome:Mapped[str]=mapped_column(String(8))
    duration_ms:Mapped[int]=mapped_column(BigInteger)
    slow:Mapped[bool]=mapped_column(Boolean)
    status:Mapped[int|None]=mapped_column(Integer,nullable=True)
    count:Mapped[int]=mapped_column(Integer)
    recorded:Mapped[int]=mapped_column(BigInteger,index=True)


class MetadataLogHandler(logging.Handler):
    def __init__(self,owner):
        super().__init__();self.owner=owner

    def emit(self, record):
        buffer=CURRENT.get()
        if buffer is not None and buffer.owner is self.owner:
            level={10:'debug',20:'info',30:'warning',40:'error',50:'critical'}.get(record.levelno,'other')
            buffer.add('log',level,'error' if record.levelno>=40 else 'ok')


class Watchers:
    def __init__(self, db, *, cap=200, slow_ms=100):
        if type(cap) is not int or not 1<=cap<=1000 or type(slow_ms) is not int or not 0<=slow_ms<=3600000:
            raise ValueError('Invalid watcher configuration')
        self.db,self.cap,self.slow_ms=db,cap,slow_ms
        self.listeners=[(db.engine,'before_cursor_execute',self._before),
            (db.engine,'after_cursor_execute',self._after),(db.engine,'handle_error',self._error),
            (db.Session,'before_flush',self._model)]
        for target,name,fn in self.listeners:event.listen(target,name,fn)
        self.handler=MetadataLogHandler(self);logging.getLogger().addHandler(self.handler)

    def close(self):
        for target,name,fn in self.listeners:
            if event.contains(target,name,fn):event.remove(target,name,fn)
        logging.getLogger().removeHandler(self.handler);self.handler.close()

    def _before(self, conn, cursor, statement, parameters, context, executemany):
        buffer=CURRENT.get()
        if buffer is not None and buffer.owner is self and not internal_sqlite_begin(conn, statement, context):
            context._pyweb_watcher_start=(buffer,time.monotonic())

    def _finish_query(self, context, outcome):
        marker=getattr(context,'_pyweb_watcher_start',None)
        if marker is not None:
            context._pyweb_watcher_start=None
            buffer,started=marker
            buffer.add('query','execute',outcome,(time.monotonic()-started)*1000)

    def _after(self,conn,cursor,statement,parameters,context,executemany):self._finish_query(context,'ok')
    def _error(self,context):self._finish_query(context.execution_context,'error')

    def _model(self,session,flush_context,instances):
        buffer=CURRENT.get()
        if buffer is not None and buffer.owner is self:
            for action,items in (('insert',session.new),('update',session.dirty),('delete',session.deleted)):
                count=len(items)
                if count:buffer.add('model',action,count=count)

    def _flush(self, buffer):
        with buffer.lock:
            buffer.closed=True;rows=list(buffer.events);dropped=buffer.dropped
        if dropped:logging.getLogger(__name__).warning('Diagnostic watcher buffer capacity exceeded')
        if not rows:return
        try:
            with muted(),self.db.transaction() as s:
                s.add_all([WatcherEntry(correlation=buffer.correlation,recorded=int(time.time()),**row) for row in rows])
        except Exception:logging.getLogger(__name__).warning('Diagnostic watcher write failed')

    def _buffer(self,correlation):
        if correlation is not None and (not isinstance(correlation,str) or not re.fullmatch(r"[a-f0-9]{32}",correlation)):
            raise ValueError("Invalid diagnostic correlation ID")
        return Buffer(self,correlation or secrets.token_hex(16),self.cap,self.slow_ms)

    @contextmanager
    def capture(self,correlation=None):
        if CURRENT.get() is not None:
            yield CURRENT.get();return
        buffer=self._buffer(correlation);token=CURRENT.set(buffer)
        try:yield buffer
        except Exception:
            buffer.add('exception','raised','error');raise
        finally:
            CURRENT.reset(token);self._flush(buffer)

    @asynccontextmanager
    async def capture_async(self,correlation):
        buffer=self._buffer(correlation);token=CURRENT.set(buffer)
        try:yield buffer
        except Exception:
            buffer.add('exception','raised','error');raise
        finally:
            CURRENT.reset(token);await run_in_threadpool(self._flush,buffer)

    def listing(self,*,kind=None,before=None,limit=50,slow=False,correlation=None):
        if kind is not None and kind not in ACTIONS:raise ValueError('Invalid watcher kind')
        if type(limit) is not int or not 1<=limit<=100:raise ValueError('Invalid watcher limit')
        if before is not None and (type(before) is not int or not 1<=before<2**63):raise ValueError('Invalid watcher cursor')
        if correlation is not None and (not isinstance(correlation,str) or not re.fullmatch(r'[a-f0-9]{32}',correlation)):raise ValueError('Invalid correlation ID')
        if type(slow) is not bool:raise ValueError('Invalid slow flag')
        stmt=select(WatcherEntry)
        if kind:stmt=stmt.where(WatcherEntry.kind==kind)
        if slow:stmt=stmt.where(WatcherEntry.slow.is_(True))
        if before is not None:stmt=stmt.where(WatcherEntry.id<before)
        if correlation is not None:stmt=stmt.where(WatcherEntry.correlation==correlation)
        with self.db.transaction() as s:
            rows=s.scalars(stmt.order_by(WatcherEntry.id.desc()).limit(limit+1)).all()
            data=[{k:getattr(r,k) for k in ('id','correlation','kind','action','outcome','duration_ms','slow','status','count','recorded')} for r in rows[:limit]]
        return {'enabled':True,'entries':data,'next_before':data[-1]['id'] if len(rows)>limit else None}


def prune(db,days=7):
    if type(days) is not int or not 1<=days<=365:raise ValueError('Invalid retention')
    with db.transaction() as s:return s.execute(delete(WatcherEntry).where(WatcherEntry.recorded<int(time.time())-days*86400)).rowcount
