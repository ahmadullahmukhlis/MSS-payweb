from contextlib import contextmanager
from .database import Database

class Connections:
    def __init__(self,urls,*,default="default"):
        if not isinstance(urls,dict) or not 1<=len(urls)<=100 or default not in urls:raise ValueError("Invalid connection inventory")
        urls=dict(urls)
        if any(not isinstance(name,str) or not name.isidentifier() for name in urls):raise ValueError('Invalid connection name')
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
            from .orm_tools import sync_call
            return sync_call(callback,session)

    def probe_connections(self,probe,*,names=None):
        if not callable(probe):raise TypeError("Probe required")
        from .orm_tools import sync_call
        selected=connection_selection(self,names)
        return {name:sync_call(probe,self.connection(name)) is True for name in selected}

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
        callbacks=dict(callbacks)
        self.require_connections(list(callbacks))
        results={}
        # Independent transactions: no distributed atomicity is implied.
        for name,fn in callbacks.items():
            with self.transaction(name) as session: results[name]=sync_call(fn,session)
        return results

def connection_selection(registry,names=None):
    names=registry.names() if names is None else names
    registry.require_connections(names)
    if len(set(names))!=len(names): raise ValueError('Duplicate connection')
    return tuple(names)

def connection_require_dialect(registry,name,dialect):
    if not isinstance(dialect,str) or not dialect: raise ValueError('Invalid dialect')
    registry.require_connections([name])
    if registry.connection(name).engine.dialect.name!=dialect: raise ValueError('Dialect mismatch')
    return registry.connection(name)

def connection_require_dialects(registry,expected):
    if not isinstance(expected,dict) or len(expected)>100 or any(not isinstance(v,str) or not v for v in expected.values()): raise ValueError('Invalid dialect contract')
    return {k:connection_require_dialect(registry,k,v) for k,v in expected.items()}

def connection_default_contract(registry,*,name,dialect=None):
    registry.require_connections([name])
    if registry.default_name()!=name: raise ValueError('Default mismatch')
    return registry.connection(name) if dialect is None else connection_require_dialect(registry,name,dialect)

def connection_inventory_delta(before,after):
    a,b=before.dialects(),after.dialects()
    return {'added':tuple(sorted(b.keys()-a.keys())),'removed':tuple(sorted(a.keys()-b.keys())),'changed':tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k])),'default_changed':before.default_name()!=after.default_name()}

def connection_select_healthy(registry,*,names=None):
    rows=registry.health_report(connection_selection(registry,names))
    return tuple(k for k,v in rows.items() if v['healthy'] is True)

def connection_require_quorum(registry,minimum,*,names=None):
    names=connection_selection(registry,names)
    if type(minimum) is not int or not 1<=minimum<=len(names): raise ValueError('Invalid quorum')
    rows=connection_select_healthy(registry,names=names)
    if len(rows)<minimum: raise RuntimeError('Connection quorum unavailable')
    return rows

def connection_probe_isolated(registry,probe,*,names=None):
    from .orm_tools import sync_call
    if not callable(probe): raise TypeError('Expected probe')
    result={}
    for name in connection_selection(registry,names):
        try: result[name]={'healthy':sync_call(probe,registry.connection(name)) is True,'error_type':None}
        except Exception as exc: result[name]={'healthy':False,'error_type':type(exc).__name__}
    return result

def connection_transaction_gate(registry,name,callback,*,dialect=None):
    from .orm_tools import sync_call
    if not callable(callback): raise TypeError('Expected callback')
    registry.require_connections([name])
    if dialect is not None: connection_require_dialect(registry,name,dialect)
    registry.require_healthy([name])
    with registry.transaction(name) as session: return sync_call(callback,session)

def connection_require_inventory(registry,expected,*,default=None):
    if not isinstance(expected,dict) or registry.dialects()!=expected: raise ValueError('Connection inventory mismatch')
    if default is not None: connection_default_contract(registry,name=default)
    return registry.connection_report()


def connection_authorized_transactions(registry,callbacks,*,actor,authorize):
    """Authorize all named connections before starting independent transactions.

    A later failure cannot undo earlier commits; the return is ordered by input.
    """
    from .orm_tools import sync_call
    if not isinstance(callbacks,dict) or not 1<=len(callbacks)<=100 or any(not callable(cb) for cb in callbacks.values()):
        raise ValueError("Invalid transaction inventory")
    callbacks=dict(callbacks)
    registry.require_connections(list(callbacks))
    if actor is None or not callable(authorize) or any(
            sync_call(authorize,actor,name) is not True for name in callbacks):
        raise PermissionError("Connection denied")
    return registry.transaction_results(callbacks)
