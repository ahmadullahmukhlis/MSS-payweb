from contextlib import contextmanager
from contextvars import ContextVar
from sqlalchemy import event
class StatementCounter:
    def __init__(self,engine):
        self.engine=engine
        self.current=ContextVar("statement_counter",default=None)
        self.closed=False
        self.listener=self._observe
        event.listen(engine,"before_cursor_execute",self.listener)
    def _observe(self,conn,cursor,statement,parameters,context,executemany):
        current=self.current.get()
        if current is not None:current["statements"]+=1
    @contextmanager
    def scope(self):
        if self.closed:raise RuntimeError("Counter closed")
        result={"statements":0}
        token=self.current.set(result)
        try:yield result
        finally:self.current.reset(token)
    def close(self):
        if not self.closed:
            event.remove(self.engine,"before_cursor_execute",self.listener)
            self.closed=True
