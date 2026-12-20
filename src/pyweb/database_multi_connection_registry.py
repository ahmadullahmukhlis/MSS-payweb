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
