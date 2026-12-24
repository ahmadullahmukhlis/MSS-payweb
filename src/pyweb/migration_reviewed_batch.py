"""Reviewed all-or-none migration batches for SQLite and PostgreSQL.

Only trusted application migrations are supported. Python side effects
outside the supplied connection are not transactional. MySQL DDL can
implicitly commit, so that dialect is deliberately excluded.
"""
import ast
import hashlib
import hmac
import json
from sqlalchemy import select, insert, delete
from alembic.migration import MigrationContext
from alembic.operations import Operations
from .orm_tools import sync_call


def _digest(document):
    return hashlib.sha256(json.dumps(document,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def _prepare(migrator,connection,rollback,steps,maximum):
    if type(rollback) is not bool or type(steps) is not int or not 1<=steps<=100:
        raise ValueError("Invalid reviewed batch policy")
    if type(maximum) is not int or not 1<=maximum<=10485760:
        raise ValueError("Invalid source budget")
    rows=migrator._status(connection)
    if len(rows)>10000:raise ValueError("Migration inventory exceeds budget")
    ledger=tuple(connection.scalars(select(migrator.table.c.name).order_by(migrator.table.c.name)))
    names=[name for name,_ in rows]
    if len(ledger)>10000 or set(ledger)-set(names):
        raise ValueError("Missing applied migration files or ledger budget exceeded")
    selected=[name for name,done in rows if done==rollback]
    if rollback:selected.reverse()
    prepared=[];manifest={}
    for name in selected[:steps]:
        if maximum<=0:raise ValueError("Migration source budget exceeded")
        raw=migrator.migration_source(name,maximum=maximum)
        maximum-=len(raw)
        parsed=ast.parse(raw,filename=name)
        entrypoints=[n.name for n in parsed.body if isinstance(n,ast.FunctionDef)
                     and n.name in ("upgrade","downgrade")]
        if sorted(entrypoints)!=["downgrade","upgrade"]:
            raise ValueError("Expected synchronous migration entrypoints")
        prepared.append((name,compile(parsed,name,"exec")))
        manifest[name]=hashlib.sha256(raw).hexdigest()
    document={"dialect":connection.dialect.name,"rollback":rollback,"steps":steps,
              "files":names,"applied":list(ledger),
              "selected":[name for name,_ in prepared],"sources":manifest}
    return document,prepared


def _dialect(migrator):
    if migrator.db.engine.dialect.name not in ("sqlite","postgresql"):
        raise NotImplementedError("Reviewed batches require SQLite or PostgreSQL")


def review_batch(migrator,*,rollback=False,steps=100,max_source_bytes=1048576):
    _dialect(migrator)
    with migrator.locked() as connection:
        document,_=_prepare(migrator,connection,rollback,steps,max_source_bytes)
        if connection.dialect.name=="postgresql":connection.commit()
    return {**document,"digest":_digest(document)}


def apply_reviewed_batch(migrator,review,*,confirmed=False,max_source_bytes=1048576):
    _dialect(migrator)
    if confirmed is not True:raise PermissionError("Migration confirmation required")
    fields={"dialect","rollback","steps","files","applied","selected","sources","digest"}
    if not isinstance(review,dict) or set(review)!=fields:
        raise ValueError("Invalid migration review")
    digest=review["digest"]
    if not isinstance(digest,str) or len(digest)!=64 or not digest.isascii():
        raise ValueError("Invalid migration review digest")
    # Only compare against freshly prepared trusted data; do not execute
    # names or source text supplied by the review document.
    with migrator.locked() as connection:
        document,prepared=_prepare(migrator,connection,review["rollback"],review["steps"],max_source_bytes)
        if not hmac.compare_digest(digest,_digest(document)) or any(review[k]!=v for k,v in document.items()):
            raise ValueError("Migration review changed")
        operation=Operations(MigrationContext.configure(connection))
        for name,compiled in prepared:
            scope={"__name__":"pyweb_reviewed_migration_"+name[:-3],
                   "__file__":str(migrator.root/name)}
            exec(compiled,scope)
            if not callable(scope.get("upgrade")) or not callable(scope.get("downgrade")):
                raise ValueError("Invalid migration entrypoints")
            if document["rollback"]:
                sync_call(scope["downgrade"],operation)
                connection.execute(delete(migrator.table).where(migrator.table.c.name==name))
            else:
                sync_call(scope["upgrade"],operation)
                connection.execute(insert(migrator.table).values(name=name))
        if connection.dialect.name=="postgresql":connection.commit()
        return tuple(document["selected"])
