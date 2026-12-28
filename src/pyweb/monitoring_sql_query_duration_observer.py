from time import monotonic
from sqlalchemy import event
class QueryDuration:
    def __init__(self,engine,record,*,clock=monotonic):
        if not callable(record):raise TypeError("Recorder required")
        self.engine,self.record,self.clock=engine,record,clock
        self.key="_pyweb_query_duration_"+str(id(self))
        self.listeners=[("before_cursor_execute",self._before),("after_cursor_execute",self._after),("handle_error",self._error)]
        for name,handler in self.listeners:event.listen(engine,name,handler)
        self.closed=False
    def _before(self,conn,cursor,statement,parameters,context,executemany):
        if (conn.dialect.name=="sqlite"
                and context.execution_options.get("_pyweb_internal_sqlite_begin") is True
                and statement.strip().upper() in ("BEGIN","BEGIN DEFERRED","BEGIN IMMEDIATE","BEGIN EXCLUSIVE")):
            return
        setattr(context,self.key,self.clock())
    def _finish(self,context,outcome):
        if context is None or not hasattr(context,self.key):return
        start=getattr(context,self.key)
        delattr(context,self.key)
        try:self.record({"outcome":outcome,"seconds":max(0,self.clock()-start)})
        except Exception:pass
    def _after(self,conn,cursor,statement,parameters,context,executemany):self._finish(context,"completed")
    def _error(self,context):self._finish(context.execution_context,"failed")
    def close(self):
        if not self.closed:
            for name,handler in self.listeners:event.remove(self.engine,name,handler)
            self.closed=True
