from contextlib import contextmanager
from contextvars import ContextVar
from threading import get_ident
from .orm_tools import sync_call,savepoint

_active=ContextVar("pyweb_unit_of_work",default=None)

class UnitOfWork:
    def __init__(self,database):
        self.database=database
        self._session=None
        self._thread=None
        self._rollback=False
    @property
    def session(self):
        if self._session is None or get_ident()!=self._thread:raise RuntimeError("No active unit of work in this thread")
        return self._session
    def rollback_only(self):
        self.session
        self._rollback=True
    def add(self,model):
        self.session.add(model)
        return model
    def delete(self,model):
        self.session.delete(model)
    def flush(self):
        self.session.flush()
    def query(self,model):
        return model.query(self.session)
    @contextmanager
    def savepoint(self):
        previous=self._rollback
        try:
            with savepoint(self.session):
                yield self
        except BaseException:
            self._rollback=previous
            raise
    @contextmanager
    def scope(self):
        if self._session is not None or _active.get() is not None:raise RuntimeError("Nested unit of work requires savepoint")
        session=self.database.Session()
        self._session=session
        self._thread=get_ident()
        self._rollback=False
        token=_active.set(self)
        try:
            session.begin()
            yield self
            if self._rollback:session.rollback()
            else:session.commit()
        except BaseException:
            session.rollback()
            raise
        finally:
            _active.reset(token)
            self._session=None
            self._thread=None
            session.close()

def current_unit_of_work():
    unit=_active.get()
    if unit is None:raise RuntimeError("No active unit of work")
    unit.session
    return unit

def run_unit_of_work(database,callback,*args,**kwargs):
    with UnitOfWork(database).scope() as unit:
        return sync_call(callback,unit,*args,**kwargs)

def unit_of_work_dependency(database):
    def dependency():
        with UnitOfWork(database).scope() as unit:yield unit
    return dependency
