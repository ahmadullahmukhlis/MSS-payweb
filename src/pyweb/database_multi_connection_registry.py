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
