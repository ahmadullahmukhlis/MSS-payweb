from pathlib import Path
from contextlib import contextmanager
from importlib.util import spec_from_file_location,module_from_spec
from sqlalchemy import Table,Column,String,MetaData,select,insert,delete,text
from alembic.migration import MigrationContext
from alembic.operations import Operations

class Migrator:
    def __init__(self,db,root='database/migrations'):
        self.db=db;self.root=Path(root)
        self.table=Table('pyweb_migrations',MetaData(),Column('name',String(255),primary_key=True))
    def files(self):return sorted(self.root.glob('[0-9]*.py'))
    def load(self,path):
        spec=spec_from_file_location('pyweb_migration_'+path.stem,path)
        module=module_from_spec(spec);spec.loader.exec_module(module)
        if not callable(getattr(module,'upgrade',None)) or not callable(getattr(module,'downgrade',None)):raise ValueError('Migration requires upgrade and downgrade')
        return module
    @contextmanager
    def locked(self):
        dialect=self.db.engine.dialect.name
        with self.db.engine.connect() as c:
            if dialect=='sqlite':
                # The Database begin listener issues BEGIN IMMEDIATE exactly once.
                # One transaction holds the writer lock and owns schema + ledger changes.
                c=c.execution_options(pyweb_sqlite_begin_mode='IMMEDIATE')
                with c.begin():
                    yield c
                return
            if dialect=='postgresql':
                c.execute(text('SELECT pg_advisory_lock(1546291138)'));c.commit()
            elif dialect in ('mysql','mariadb'):
                if c.execute(text("SELECT GET_LOCK(CONCAT('pyweb:', LEFT(SHA2(DATABASE(),256),48)), 30)")).scalar()!=1:raise RuntimeError('Migration lock unavailable')
                c.commit()
            else:raise NotImplementedError('Migration locking unsupported for this dialect')
            try:
                yield c
            finally:
                if c.in_transaction():c.rollback()
                try:
                    if dialect=='postgresql':c.execute(text('SELECT pg_advisory_unlock(1546291138)'))
                    else:c.execute(text("SELECT RELEASE_LOCK(CONCAT('pyweb:', LEFT(SHA2(DATABASE(),256),48)))"))
                    c.commit()
                except BaseException:c.invalidate();raise
    def _status(self,c):
        self.table.create(c,checkfirst=True)
        done=set(c.scalars(select(self.table.c.name)))
        return [(p.name,p.name in done) for p in self.files()]
    def status(self):
        with self.locked() as c:
            result=self._status(c)
            if self.db.engine.dialect.name!='sqlite':c.commit()
            return result
    def history(self):
        with self.locked() as c:
            self.table.create(c,checkfirst=True)
            result=list(c.scalars(select(self.table.c.name).order_by(self.table.c.name)))
            if self.db.engine.dialect.name!='sqlite':c.commit()
            return result
    def plan(self,*,rollback=False,steps=None):
        if steps is not None and (type(steps) is not int or steps<1):raise ValueError('Invalid migration steps')
        rows=self.status()
        result=[name for name,applied in rows if applied==rollback]
        if rollback:result.reverse()
        return result[:steps]
    def pending(self):
        return tuple(name for name,applied in self.status() if not applied)

    def applied(self):
        return tuple(name for name,applied in self.status() if applied)

    def pending_count(self):
        return len(self.pending())

    def applied_count(self):
        return len(self.applied())

    def has_pending(self):
        return bool(self.pending())

    def is_applied(self,name):
        return name in self.history()

    def next_pending(self):
        return next(iter(self.pending()),None)

    def last_applied(self):
        history=self.history()
        return history[-1] if history else None

    def missing_applied_files(self):
        known={name for name,_ in self.status()}
        return tuple(name for name in self.history() if name not in known)

    def inventory(self):
        rows=self.status()
        return {'total':len(rows),'applied':sum(done for _,done in rows),'pending':sum(not done for _,done in rows)}

    def _apply(self,rollback,steps):
        if steps is not None and (type(steps) is not int or steps<1):raise ValueError('Invalid migration steps')
        with self.locked() as c:
            rows=self._status(c)
            files={name for name,_ in rows}
            applied=set(c.scalars(select(self.table.c.name)))
            if applied-files:raise ValueError('Applied migration files missing; restore them before migrating')
            pending=[name for name,done in rows if done==rollback]
            if rollback:pending.reverse()
            pending=pending[:steps]
            if self.db.engine.dialect.name!='sqlite':c.commit()
            for name in pending:
                module=self.load(self.root/name)
                operations=Operations(MigrationContext.configure(c))
                if rollback:
                    module.downgrade(operations)
                    c.execute(delete(self.table).where(self.table.c.name==name))
                else:
                    module.upgrade(operations)
                    c.execute(insert(self.table).values(name=name))
                if self.db.engine.dialect.name!='sqlite':c.commit()
            return pending
    def upgrade(self,steps=None):return self._apply(False,steps)
    def rollback_steps(self,steps=1):return self._apply(True,steps)
    def rollback(self):return bool(self.rollback_steps())
