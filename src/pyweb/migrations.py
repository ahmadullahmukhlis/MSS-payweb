from pathlib import Path
from importlib.util import spec_from_file_location,module_from_spec
from sqlalchemy import Table,Column,String,MetaData,select,insert,delete
from alembic.migration import MigrationContext
from alembic.operations import Operations
class Migrator:
    def __init__(self,db,root='database/migrations'):
        self.db=db; self.root=Path(root); self.table=Table('pyweb_migrations',MetaData(),Column('name',String(255),primary_key=True))
    def files(self): return sorted(self.root.glob('[0-9]*.py'))
    def load(self,path):
        spec=spec_from_file_location('pyweb_migration_'+path.stem,path); module=module_from_spec(spec); spec.loader.exec_module(module); return module
    def status(self):
        with self.db.engine.begin() as c:
            self.table.create(c,checkfirst=True); done=set(c.scalars(select(self.table.c.name))); return [(p.name,p.name in done) for p in self.files()]
    def upgrade(self):
        for path,done in self.status():
            if not done:
                with self.db.engine.begin() as c:
                    self.load(self.root/path).upgrade(Operations(MigrationContext.configure(c))); c.execute(insert(self.table).values(name=path))
    def rollback(self):
        done=[p for p,applied in self.status() if applied]
        if not done: return False
        path=done[-1]
        with self.db.engine.begin() as c:
            self.load(self.root/path).downgrade(Operations(MigrationContext.configure(c))); c.execute(delete(self.table).where(self.table.c.name==path))
        return True
