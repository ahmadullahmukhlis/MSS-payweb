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
        """Load bounded, application-owned source rather than cached bytecode."""
        from inspect import iscoroutinefunction, isgeneratorfunction, isasyncgenfunction, signature
        path=Path(path)
        trusted=self.migration_path(path.name)
        if path.absolute()!=trusted.absolute():
            raise ValueError("Migration outside inventory")
        raw=self.migration_source(path.name)
        spec=spec_from_file_location('pyweb_migration_'+path.stem,path)
        module=module_from_spec(spec)
        exec(compile(raw,str(path),"exec"),module.__dict__)
        for name in ("upgrade","downgrade"):
            callback=getattr(module,name,None)
            call=getattr(callback,"__call__",None)
            if (not callable(callback) or any(
                    check(candidate) for candidate in (callback,call)
                    for check in (iscoroutinefunction,isgeneratorfunction,isasyncgenfunction))):
                raise ValueError("Migration requires synchronous upgrade and downgrade")
            try:signature(callback).bind(object())
            except (TypeError,ValueError):raise ValueError("Invalid migration signature") from None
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
        if type(rollback) is not bool:raise ValueError("Invalid rollback flag")
        snapshot=self.ledger_snapshot()
        if snapshot["missing"]:raise ValueError("Applied migration files missing; restore them before migrating")
        result=list(snapshot["applied"] if rollback else snapshot["pending"])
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
        return self.ledger_snapshot()["missing"]

    def inventory(self):
        rows=self.status()
        return {'total':len(rows),'applied':sum(done for _,done in rows),'pending':sum(not done for _,done in rows)}

    def _apply(self,rollback,steps):
        from .orm_tools import sync_call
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
                    result=sync_call(module.downgrade,operations)
                else:
                    result=sync_call(module.upgrade,operations)
                from inspect import isgenerator,isasyncgen
                if isgenerator(result):
                    result.close()
                    raise ValueError("Migration returned a lazy generator")
                if isasyncgen(result):
                    raise ValueError("Migration returned a lazy generator")
                if rollback:
                    c.execute(delete(self.table).where(self.table.c.name==name))
                else:
                    c.execute(insert(self.table).values(name=name))
                if self.db.engine.dialect.name!='sqlite':c.commit()
            return pending
    def upgrade(self,steps=None):return self._apply(False,steps)
    def rollback_steps(self,steps=1):return self._apply(True,steps)
    def rollback(self):return bool(self.rollback_steps())

    def ledger_snapshot(self):
        """Read file and ledger inventory under a single migration lock."""
        with self.locked() as connection:
            self.table.create(connection, checkfirst=True)
            files = tuple(path.name for path in self.files())
            applied = tuple(connection.scalars(select(self.table.c.name).order_by(self.table.c.name)))
            if self.db.engine.dialect.name != 'sqlite':
                connection.commit()
        known, done = set(files), set(applied)
        return {"files": files, "applied": applied,
                "pending": tuple(name for name in files if name not in done),
                "missing": tuple(name for name in applied if name not in known)}

    def migration_exists(self, name):
        return any(path.name == name for path in self.files())

    def migration_path(self, name):
        """Resolve an inventoried migration, rejecting paths outside the root."""
        for path in self.files():
            if (path.name == name and not path.is_symlink() and path.is_file()
                    and path.resolve().is_relative_to(self.root.resolve())):
                return path
        raise KeyError("Unknown migration")

    def migration_source(self, name, *, maximum=1048576):
        if type(maximum) is not int or not 1 <= maximum <= 10485760:
            raise ValueError("Invalid source budget")
        import os,stat
        path=self.migration_path(name)
        flags=os.O_RDONLY|getattr(os,"O_NOFOLLOW",0)|getattr(os,"O_NONBLOCK",0)|getattr(os,"O_BINARY",0)
        fd=os.open(path,flags)
        with os.fdopen(fd,"rb") as source:
            before=os.fstat(source.fileno())
            if not stat.S_ISREG(before.st_mode) or before.st_size>maximum:
                raise ValueError("Invalid migration source or source budget exceeded")
            data=source.read(maximum+1)
            after=os.fstat(source.fileno())
            current=path.lstat()
            def identity(row):
                return (row.st_dev,row.st_ino,row.st_size,row.st_mtime_ns,row.st_ctime_ns)
            if identity(before)!=identity(after) or identity(after)!=identity(current):
                raise ValueError("Migration source changed during read")
        if len(data) > maximum:
            raise ValueError("Migration source budget exceeded")
        return data

    def migration_digest(self, name, *, maximum=1048576):
        import hashlib
        return hashlib.sha256(self.migration_source(name, maximum=maximum)).hexdigest()

    def migration_syntax_valid(self, name, *, maximum=1048576):
        try:
            compile(self.migration_source(name, maximum=maximum), name, "exec")
        except SyntaxError:
            return False
        return True

    def migration_entrypoints(self, name, *, maximum=1048576):
        """Inspect top-level synchronous declarations without importing a migration."""
        import ast
        module = ast.parse(self.migration_source(name, maximum=maximum), filename=name)
        return tuple(node.name for node in module.body
                     if isinstance(node, ast.FunctionDef) and node.name in ("upgrade", "downgrade"))

    def migration_source_inventory(self, *, maximum_files=1000, maximum=1048576):
        if type(maximum_files) is not int or not 1 <= maximum_files <= 10000:
            raise ValueError("Invalid file budget")
        if type(maximum) is not int or not 1 <= maximum <= 10485760:
            raise ValueError("Invalid source budget")
        files = self.files()
        if len(files) > maximum_files:
            raise ValueError("Migration inventory budget exceeded")
        return {path.name: self.migration_digest(path.name, maximum=maximum) for path in files}

    def ledger_consistent(self):
        snapshot = self.ledger_snapshot()
        return not snapshot["missing"]

    def migration_preflight(self, *, maximum_files=1000, maximum=1048576):
        import ast
        import hashlib
        if type(maximum_files) is not int or not 1 <= maximum_files <= 10000:
            raise ValueError("Invalid file budget")
        if type(maximum) is not int or not 1 <= maximum <= 10485760:
            raise ValueError("Invalid source budget")
        snapshot = self.ledger_snapshot()
        if len(snapshot["files"]) > maximum_files:
            raise ValueError("Migration inventory budget exceeded")
        digests = {}
        invalid = []
        for name in snapshot["files"]:
            # Validate exactly the bytes whose digest is reported.
            raw = self.migration_source(name, maximum=maximum)
            digests[name] = hashlib.sha256(raw).hexdigest()
            try:
                compile(raw, name, "exec")
                module = ast.parse(raw, filename=name)
            except SyntaxError:
                invalid.append(name)
                continue
            declarations = [node for node in module.body
                            if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef))
                            and node.name in ("upgrade","downgrade")]
            def accepts_operations(node):
                if not isinstance(node,ast.FunctionDef):
                    return False
                # Ignore nested scopes: only yields in the entrypoint itself make it lazy.
                pending=list(node.body)
                while pending:
                    child=pending.pop()
                    if isinstance(child,(ast.Yield,ast.YieldFrom)):
                        return False
                    if not isinstance(child,(ast.FunctionDef,ast.AsyncFunctionDef,ast.Lambda,ast.ClassDef)):
                        pending.extend(ast.iter_child_nodes(child))
                args=node.args
                positional=len(args.posonlyargs)+len(args.args)
                required=positional-len(args.defaults)
                return (required<=1 and (positional>=1 or args.vararg is not None)
                        and all(default is not None for default in args.kw_defaults))
            if (sorted(node.name for node in declarations)!=["downgrade","upgrade"]
                    or not all(accepts_operations(node) for node in declarations)):
                invalid.append(name)
        return {"ready": not (snapshot["missing"] or invalid),
                "missing": snapshot["missing"], "invalid": tuple(invalid),
                "digests": digests, "pending": snapshot["pending"]}


    def release_manifest(self,*,maximum_files=1000,maximum=1048576):
        return self.migration_source_inventory(maximum_files=maximum_files,maximum=maximum)

    def validate_manifest(self,manifest):
        import re
        from collections.abc import Mapping
        if not isinstance(manifest,Mapping) or len(manifest)>10000 or any(not isinstance(name,str) or not (name[0:1].isdigit() and name.endswith(".py") and len(name)<=255 and "/" not in name and chr(92) not in name and all(ord(c)>=32 and ord(c)!=127 for c in name)) or not isinstance(digest,str) or not re.fullmatch(r"[0-9a-f]{64}",digest) for name,digest in manifest.items()):
            raise ValueError("Invalid migration manifest")
        return dict(sorted(manifest.items()))

    def manifest_digest(self,manifest):
        import hashlib,json
        normalized=self.validate_manifest(manifest)
        return hashlib.sha256(json.dumps(normalized,sort_keys=True,separators=(",",":")).encode("utf-8")).hexdigest()

    def manifest_diff(self,expected,actual):
        expected,actual=self.validate_manifest(expected),self.validate_manifest(actual)
        return {"added":tuple(sorted(actual.keys()-expected.keys())),"removed":tuple(sorted(expected.keys()-actual.keys())),"changed":tuple(sorted(k for k in expected.keys()&actual.keys() if expected[k]!=actual[k]))}

    def verify_manifest(self,expected,*,maximum_files=1000,maximum=1048576):
        expected=self.validate_manifest(expected)
        actual=self.release_manifest(maximum_files=maximum_files,maximum=maximum)
        diff=self.manifest_diff(expected,actual)
        return {"valid":not any(diff.values()),**diff}

    def require_manifest(self,expected,**options):
        report=self.verify_manifest(expected,**options)
        if not report["valid"]:
            raise ValueError("Migration source drift detected")
        return report

    def applied_source_drift(self,expected,*,maximum_files=1000,maximum=1048576):
        report=self.verify_manifest(expected,maximum_files=maximum_files,maximum=maximum)
        applied=set(self.ledger_snapshot()["applied"])
        return tuple(sorted(applied.intersection(report["removed"]+report["changed"]+report["added"])))

    def pending_manifest(self,*,maximum_files=1000,maximum=1048576):
        pending=set(self.ledger_snapshot()["pending"])
        return {k:v for k,v in self.release_manifest(maximum_files=maximum_files,maximum=maximum).items() if k in pending}

    def manifest_release_report(self,expected,*,maximum_files=1000,maximum=1048576):
        expected=self.validate_manifest(expected)
        preflight=self.migration_preflight(maximum_files=maximum_files,maximum=maximum)
        changes=self.manifest_diff(expected,preflight["digests"])
        return {"ready":preflight["ready"] and not any(changes.values()),"changes":changes,"invalid":preflight["invalid"],"missing":preflight["missing"],"pending":preflight["pending"]}

    def require_release(self,expected,**options):
        report=self.manifest_release_report(expected,**options)
        if not report["ready"]:
            raise ValueError("Migration release is not ready")
        return report

    def preview_sql(self, names, **options):
        """Render SQL for explicit trusted migration files without a connection."""
        from .migration_sql_preview import preview_sql
        return preview_sql(self, names, **options)


    def review_batch(self, *, rollback=False, steps=100, max_source_bytes=1048576):
        """Review a bounded migration batch under the database migration lock."""
        from .migration_reviewed_batch import review_batch
        return review_batch(self,rollback=rollback,steps=steps,max_source_bytes=max_source_bytes)

    def apply_reviewed_batch(self, review, *, confirmed=False, max_source_bytes=1048576):
        """Recheck ledger and source bytes before executing reviewed migrations."""
        from .migration_reviewed_batch import apply_reviewed_batch
        return apply_reviewed_batch(self,review,confirmed=confirmed,max_source_bytes=max_source_bytes)
