from contextlib import contextmanager
from contextvars import ContextVar
from sqlalchemy import event
from threading import RLock
from .watcher_hooks import internal_sqlite_begin

class _Count(dict):
    def __init__(self):
        super().__init__(statements=0)
        self.active=True

class StatementCounter:
    def __init__(self,engine):
        self.engine=engine
        self.current=ContextVar("statement_counter",default=None)
        self.closed=False
        self._lock=RLock()
        self.listener=self._observe
        event.listen(engine,"before_cursor_execute",self.listener)
    def _observe(self,conn,cursor,statement,parameters,context,executemany):
        current=self.current.get()
        with self._lock:
            if not self.closed and current is not None and current.active and not internal_sqlite_begin(conn,statement,context):
                current["statements"]+=1
    @contextmanager
    def scope(self):
        with self._lock:
            if self.closed:raise RuntimeError("Counter closed")
            result=_Count()
        token=self.current.set(result)
        try:yield result
        finally:
            with self._lock:result.active=False
            self.current.reset(token)
    def close(self):
        with self._lock:
            if self.closed:return
            self.closed=True
        event.remove(self.engine,"before_cursor_execute",self.listener)

def statement_budget(maximum):
    if type(maximum) is not int or not 0<=maximum<=100000:raise ValueError('Invalid query budget')
    return maximum

def statement_count(result):
    if not isinstance(result,dict) or type(result.get('statements')) is not int or result['statements']<0:raise ValueError('Invalid statement count')
    return result['statements']

def statement_budget_report(result,maximum):
    count=statement_count(result);maximum=statement_budget(maximum)
    return {'statements':count,'maximum':maximum,'remaining':max(0,maximum-count),'within_budget':count<=maximum}

def require_statement_budget(result,maximum):
    report=statement_budget_report(result,maximum)
    if not report['within_budget']:raise RuntimeError('SQL statement budget exceeded')
    return report

def nested_statement_scope(counter):
    @contextmanager
    def scope():
        parent=counter.current.get()
        result=None
        try:
            with counter.scope() as result:yield result
        finally:
            with counter._lock:
                if result is not None and parent is not None and parent.active and not counter.closed:
                    parent['statements']+=result['statements']
    return scope()

def budgeted_statement_scope(counter,maximum):
    statement_budget(maximum)
    @contextmanager
    def scope():
        with nested_statement_scope(counter) as result:
            yield result
            require_statement_budget(result,maximum)
    return scope()

def measure_statements(counter,callback,*args,**kwargs):
    from .orm_tools import sync_call
    if not callable(callback):raise TypeError('Callback required')
    with nested_statement_scope(counter) as result:value=sync_call(callback,*args,**kwargs)
    return {'value':value,'statements':statement_count(result)}

def run_statement_budget(counter,maximum,callback,*args,**kwargs):
    from .orm_tools import sync_call
    if not callable(callback):raise TypeError('Callback required')
    with budgeted_statement_scope(counter,maximum):return sync_call(callback,*args,**kwargs)

def transaction_statement_budget(db,counter,maximum,callback):
    from .orm_tools import sync_call
    if not callable(callback):raise TypeError('Callback required')
    statement_budget(maximum)
    with db.transaction() as session:
        with budgeted_statement_scope(counter,maximum):
            result=sync_call(callback,session);session.flush();return result

def statement_budget_dependency(counter,maximum):
    statement_budget(maximum)
    def dependency():
        with budgeted_statement_scope(counter,maximum) as result:yield result
    return dependency
