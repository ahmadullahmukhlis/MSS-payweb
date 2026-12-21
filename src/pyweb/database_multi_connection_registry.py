from contextlib import contextmanager
from .database import Database

class Connections:
    def __init__(self,urls,*,default="default"):
        if default not in urls:raise ValueError("Default connection missing")
        self.default=default
        self.databases={}
        try:
            for name,url in urls.items():
                if not isinstance(name,str) or not name.isidentifier():raise ValueError("Invalid connection name")
                self.databases[name]=Database(url)
        except Exception:
            self.close()
            raise
    def connection(self,name=None):return self.databases[self.default if name is None else name]
    @contextmanager
    def transaction(self,name=None):
        with self.connection(name).transaction() as session:yield session
    def close(self):
        for db in self.databases.values():db.engine.dispose()

    def names(self):
        return tuple(sorted(self.databases))

    def has(self,name):
        return isinstance(name,str) and name in self.databases

    def default_name(self):
        return self.default

    def require_connections(self,names):
        missing=self.missing_connections(names)
        if missing:raise KeyError("Required connection missing")
        return True

    def missing_connections(self,names):
        if not isinstance(names,(list,tuple)) or len(names)>100 or any(not isinstance(n,str) for n in names):raise ValueError("Invalid connection selection")
        return tuple(dict.fromkeys(n for n in names if n not in self.databases))

    def dialects(self):
        return {name:self.connection(name).engine.dialect.name for name in self.names()}

    def by_dialect(self,dialect):
        return tuple(name for name,value in self.dialects().items() if value==dialect)

    def connection_report(self):
        return {"default":self.default,"connections":self.names(),"dialects":self.dialects()}

    def run_transaction(self,callback,*,name=None):
        if not callable(callback):raise TypeError("Callback required")
        with self.transaction(name) as session:
            return callback(session)

    def probe_connections(self,probe,*,names=None):
        if not callable(probe):raise TypeError("Probe required")
        selected=self.names() if names is None else names
        self.require_connections(list(selected))
        return {name:probe(self.connection(name)) is True for name in selected}

    def count(self):
        return len(self.databases)

    def has_all(self,names):
        return not self.missing_connections(names)

    def has_any(self,names):
        missing=set(self.missing_connections(names))
        return any(n not in missing for n in names)

    def selected_dialects(self,names):
        self.require_connections(names)
        return {n:self.connection(n).engine.dialect.name for n in names}

    def dialect_counts(self):
        from collections import Counter
        return dict(Counter(self.dialects().values()))

    def ping(self,name=None):
        from sqlalchemy import text
        with self.connection(name).engine.connect() as conn:
            return conn.execute(text('SELECT 1')).scalar_one()==1

    def health_report(self,names=None):
        from sqlalchemy.exc import SQLAlchemyError
        selected=self.names() if names is None else names
        self.require_connections(selected)
        result={}
        for name in selected:
            try: ok=self.ping(name)
            except SQLAlchemyError as exc: result[name]={'healthy':False,'error_type':type(exc).__name__}
            else: result[name]={'healthy':ok,'error_type':None}
        return result

    def require_healthy(self,names=None):
        rows=self.health_report(names)
        if not all(row['healthy'] for row in rows.values()): raise RuntimeError('Database health check failed')
        return rows

    def with_default(self,name):
        from copy import copy
        self.require_connections([name])
        view=copy(self);view.default=name
        return view

    def transaction_results(self,callbacks):
        from .orm_tools import sync_call
        if not isinstance(callbacks,dict) or len(callbacks)>100 or any(not callable(fn) for fn in callbacks.values()): raise ValueError('Invalid callbacks')
        self.require_connections(list(callbacks))
        results={}
        # Independent transactions: no distributed atomicity is implied.
        for name,fn in callbacks.items():
            with self.transaction(name) as session: results[name]=sync_call(fn,session)
        return results
