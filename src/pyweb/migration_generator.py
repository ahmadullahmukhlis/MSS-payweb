"""Reviewable Alembic migration generation against explicitly selected metadata."""
import ast
import datetime
import re
from pathlib import Path
from alembic.autogenerate import produce_migrations,render_python_code
from alembic.migration import MigrationContext
from alembic.operations import ops
from sqlalchemy import MetaData
from sqlalchemy.schema import CreateTable,CreateIndex

def _metadata(metadata):
    if not isinstance(metadata,MetaData):raise TypeError("SQLAlchemy MetaData required")
    if any(t.schema is not None or t.name=="pyweb_migrations" for t in metadata.tables.values()):
        raise ValueError("Use default-schema application metadata without migration ledger")
    return metadata

def _requires_review(operation):
    safe=(ops.CreateTableOp,ops.AddColumnOp,ops.CreateIndexOp,ops.CreateUniqueConstraintOp,ops.CreateForeignKeyOp)
    if not isinstance(operation,safe):return True
    if isinstance(operation,ops.AddColumnOp):
        column=operation.column
        # Python-side defaults do not populate existing database rows.
        return column.nullable is False and column.server_default is None
    return False

def _write_exclusive(target,source):
    import os,tempfile
    temporary=None
    try:
        with tempfile.NamedTemporaryFile(mode="w",encoding="utf-8",dir=target.parent,prefix=".migration-",delete=False) as stream:
            temporary=Path(stream.name)
            stream.write(source);stream.flush();os.fsync(stream.fileno())
        os.link(temporary,target)
    finally:
        if temporary is not None:temporary.unlink(missing_ok=True)
    return target

def _operations(container):
    for operation in container.ops:
        if hasattr(operation,"ops"):yield from _operations(operation)
        else:yield operation

class MigrationGenerator:
    def __init__(self,migrator,metadata):
        self.migrator=migrator
        self.metadata=_metadata(metadata)
    def _context(self,connection):
        known=set(self.metadata.tables)
        def include_name(name,type_,parent_names):
            return type_!="table" or name in known
        return MigrationContext.configure(connection,opts={
            "target_metadata":self.metadata,"include_name":include_name,
            "compare_type":True,"compare_server_default":False})
    def _changes(self,connection):
        context=self._context(connection)
        script=produce_migrations(context,self.metadata)
        return context,script
    def _pending(self,connection):
        return [name for name,applied in self.migrator._status(connection) if not applied]
    def _inspect(self):
        with self.migrator.locked() as connection:
            context,script=self._changes(connection)
            return self._describe(script)
    def _describe(self,script):
        return [self._describe_operation(op) for op in _operations(script.upgrade_ops)]
    @staticmethod
    def _describe_operation(op):
        return {"operation":type(op).__name__,"table":getattr(op,"table_name",None),
                "column":getattr(op,"column_name",getattr(getattr(op,"column",None),"name",None))}
    def changes(self):
        return self._inspect()
    def drift(self):
        return bool(self.changes())
    def pending(self):
        return self.migrator.plan()
    def generate(self,name,*,allow_destructive=False):
        if not isinstance(name,str) or not re.fullmatch(r"[a-z][a-z0-9_]{0,79}",name):raise ValueError("Invalid migration name")
        if type(allow_destructive) is not bool:raise ValueError("Invalid destructive approval")
        with self.migrator.locked() as connection:
            rows=self.migrator._status(connection)
            from sqlalchemy import select
            result=connection.scalars(select(self.migrator.table.c.name).limit(10001))
            try:applied=set(result)
            finally:result.close()
            if len(rows)>10000 or len(applied)>10000:raise ValueError("Migration inventory exceeds budget")
            if applied-{name for name,_ in rows}:raise ValueError("Applied migration files missing")
            if any(not done for _,done in rows):raise ValueError("Apply pending migrations first")
            if connection.dialect.name!="sqlite":connection.commit()
            context,script=self._changes(connection)
            if script.upgrade_ops.is_empty():return None
            if not allow_destructive and any(_requires_review(op) for op in _operations(script.upgrade_ops)):
                raise ValueError("Potentially destructive changes require explicit approval")
            options={"migration_context":context,"render_as_batch":connection.dialect.name=="sqlite"}
            up=render_python_code(script.upgrade_ops,**options)
            down=render_python_code(script.downgrade_ops,**options)
            source="import sqlalchemy as sa\n\ndef upgrade(op):\n"+up+"\n\ndef downgrade(op):\n"+down+"\n"
            ast.parse(source)
            stamp=datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d%H%M%S%f")
            root=self.migrator.root
            root.mkdir(parents=True,exist_ok=True)
            target=root/(stamp+"_"+name+".py")
            return _write_exclusive(target,source)
    def schema_sql(self):
        dialect=self.migrator.db.engine.dialect
        statements=[]
        for table in self.metadata.sorted_tables:
            statements.append(str(CreateTable(table).compile(dialect=dialect)).strip()+";")
            for index in sorted(table.indexes,key=lambda i:i.name or ""):
                statements.append(str(CreateIndex(index).compile(dialect=dialect)).strip()+";")
        return "\n\n".join(statements)+"\n" if statements else ""
    def dump(self,path):
        target=Path(path)
        return _write_exclusive(target,self.schema_sql())

    def table_names(self):
        return tuple(sorted(self.metadata.tables))

    def column_names(self,table):
        return tuple(self.metadata.tables[table].columns.keys())

    def index_names(self,table):
        return tuple(sorted(i.name for i in self.metadata.tables[table].indexes if i.name is not None))

    def changes_for(self,table):
        if not isinstance(table,str) or not table: raise ValueError('Invalid table')
        return tuple(row for row in self.changes() if row['table']==table)

    def operation_counts(self):
        from collections import Counter
        return dict(Counter(row['operation'] for row in self.changes()))

    def affected_tables(self):
        return tuple(sorted({row['table'] for row in self.changes() if row['table'] is not None}))

    def destructive_changes(self):
        with self.migrator.locked() as connection:
            _,script=self._changes(connection)
            return tuple(self._describe_operation(op) for op in _operations(script.upgrade_ops) if _requires_review(op))

    def review_report(self):
        from collections import Counter
        with self.migrator.locked() as connection:
            _,script=self._changes(connection)
            operations=tuple(_operations(script.upgrade_ops))
            rows=[self._describe_operation(op) for op in operations]
            return {'changes':rows,'counts':dict(Counter(row['operation'] for row in rows)),'requires_review':any(_requires_review(op) for op in operations)}

    def schema_digest(self):
        import hashlib
        return hashlib.sha256(self.schema_sql().encode('utf-8')).hexdigest()

    def assert_no_drift(self):
        if self.drift(): raise RuntimeError('Unapplied schema changes')
        return True

def migration_change_inventory(changes,*,maximum=1000):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=10000:raise ValueError("Invalid budget")
    rows=tuple(islice(changes,maximum+1))
    if len(rows)>maximum:raise ValueError("Migration operation budget exceeded")
    for row in rows:
        if not isinstance(row,dict) or set(row)!={"operation","table","column"} or not isinstance(row["operation"],str) or not row["operation"] or any(v is not None and not isinstance(v,str) for v in (row["table"],row["column"])):raise ValueError("Invalid migration operation")
    return tuple(dict(row) for row in rows)

def migration_review_policy(*,allowed_tables,allowed_operations,maximum=100):
    for values in (allowed_tables,allowed_operations):
        if not isinstance(values,(list,tuple)) or not values or len(values)>1000 or any(not isinstance(v,str) or not v for v in values):raise ValueError("Invalid migration allowlist")
    migration_change_inventory([],maximum=maximum)
    return {"allowed_tables":tuple(dict.fromkeys(allowed_tables)),"allowed_operations":tuple(dict.fromkeys(allowed_operations)),"maximum":maximum}

def migration_review_changes(changes,policy):
    policy=migration_review_policy(**policy)
    rows=migration_change_inventory(changes,maximum=policy["maximum"])
    denied=tuple(row for row in rows if row["table"] not in policy["allowed_tables"] or row["operation"] not in policy["allowed_operations"])
    return {"allowed":not denied,"changes":rows,"denied":denied}

def migration_require_review(changes,policy):
    report=migration_review_changes(changes,policy)
    if not report["allowed"]:raise PermissionError("Migration operation denied")
    return report

def migration_review_digest(changes):
    import hashlib,json
    return hashlib.sha256(json.dumps(migration_change_inventory(changes),sort_keys=True,separators=(",",":")).encode()).hexdigest()

def migration_review_snapshot(generator,policy):
    report=migration_review_changes(generator.changes(),policy)
    return {**report,"digest":migration_review_digest(report["changes"])}

def migration_review_unchanged(generator,policy,expected):
    import hmac
    report=migration_review_snapshot(generator,policy)
    if not report["allowed"] or not isinstance(expected,str) or not hmac.compare_digest(report["digest"],expected):raise PermissionError("Migration plan changed or denied")
    return report

def migration_review_table_report(changes):
    from collections import Counter
    return dict(Counter(row["table"] for row in migration_change_inventory(changes)))

def migration_review_schema_gate(generator,expected):
    import hmac
    if not isinstance(expected,str) or not hmac.compare_digest(generator.schema_digest(),expected):raise RuntimeError("Schema digest mismatch")
    return True

def migration_review_release(generator,policy,expected_schema):
    migration_review_schema_gate(generator,expected_schema)
    report=migration_review_snapshot(generator,policy)
    return {**report,"ready":report["allowed"] and not report["changes"] and not generator.pending()}
