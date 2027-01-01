"""Explicit ORM extensions; application policies remain responsible for authorization."""
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from types import MappingProxyType
import inspect as pyinspect
import re
import time
from sqlalchemy import Integer, inspect, select, func, or_, and_, UniqueConstraint, event
from sqlalchemy.orm import object_session
from sqlalchemy.sql.elements import ColumnElement
from .database import Database, Model, Query, SoftDeletes


def column(model, name):
    if not isinstance(name, str) or name not in inspect(model).column_attrs:
        raise ValueError('Unknown mapped column')
    return getattr(model, name)


def sync_call(fn, *args, **kwargs):
    result = fn(*args, **kwargs)
    if pyinspect.isawaitable(result):
        if pyinspect.iscoroutine(result): result.close()
        raise TypeError('Expected synchronous callback')
    if pyinspect.isgenerator(result):
        result.close()
        raise TypeError("Expected completed synchronous callback")
    if pyinspect.isasyncgen(result):
        raise TypeError("Expected completed synchronous callback")
    return result


def predicate(value):
    if not isinstance(value, ColumnElement): raise TypeError('Expected SQL predicate')
    return value


def global_predicates(model, session):
    scopes = getattr(model, '__query_scopes__', ())
    if not isinstance(scopes, tuple) or len(scopes) > 16: raise ValueError('Expected tuple of query scopes')
    if any(not callable(scope) for scope in scopes):raise TypeError("Expected callable query scopes")
    return [predicate(sync_call(scope, model, session)) for scope in scopes]


def local_scope(query, name, *args, **kwargs):
    if not isinstance(name, str) or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]{0,63}', name): raise ValueError('Invalid scope name')
    fn = getattr(query.model, 'scope_'+name, None)
    if not callable(fn): raise ValueError('Unknown local scope')
    result = sync_call(fn, query, *args, **kwargs)
    if not isinstance(result, Query) or result.model is not query.model or result.session is not query.session:
        raise TypeError('Scope must return a query for the same model and session')
    return result


def _integer_pk(model):
    mapper = inspect(model)
    if len(mapper.primary_key) != 1 or not isinstance(mapper.primary_key[0].type, Integer):
        raise ValueError('Expected single integer primary key')
    return getattr(model, mapper.get_property_by_column(mapper.primary_key[0]).key)


class MorphMap:
    """Generic relation for explicit trusted aliases and integer target identifiers."""
    def __init__(self, models):
        if not isinstance(models, dict) or not 1 <= len(models) <= 64 or any(not isinstance(k,str) or not re.fullmatch(r'[a-z][a-z0-9_-]{0,31}',k) or not isinstance(m,type) or not issubclass(m,Model) for k,m in models.items()) or len(set(models.values()))!=len(models):
            raise ValueError('Invalid morph map')
        for model in models.values(): _integer_pk(model)
        self.models=MappingProxyType(dict(models))

    def _fields(self,session,source,type_field,id_field):
        if not isinstance(source,Model) or object_session(source) is not session or not inspect(source).persistent or source in session.deleted or (isinstance(source,SoftDeletes) and source.deleted_at is not None):
            raise ValueError('Expected active persistent source in current session')
        if type_field==id_field: raise ValueError('Expected distinct morph fields')
        column(type(source),type_field);column(type(source),id_field)

    def associate(self,session,source,target,*,type_field,id_field,authorize):
        self._fields(session,source,type_field,id_field)
        aliases=[alias for alias,model in self.models.items() if type(target) is model]
        if not aliases or object_session(target) is not session or not inspect(target).persistent or target in session.deleted or (isinstance(target,SoftDeletes) and target.deleted_at is not None):
            raise ValueError('Expected active registered target in current session')
        if sync_call(authorize,source,target) is not True: raise PermissionError('Morph association denied')
        setattr(source,type_field,aliases[0]);setattr(source,id_field,inspect(target).identity[0]);session.flush()
        return source

    def resolve(self,session,source,*,type_field,id_field,authorize):
        self._fields(session,source,type_field,id_field)
        alias,ident=getattr(source,type_field),getattr(source,id_field)
        model=self.models.get(alias) if isinstance(alias,str) else None
        if model is None or type(ident) is not int:return None
        target=model.find(session,ident)
        return target if target is not None and sync_call(authorize,source,target) is True else None


def chunks(query, size=100, *, maximum=None):
    """Bounded keyset pages ordered by a single integer PK; no offset or prior limit."""
    if type(size) is not int or not 1<=size<=1000:raise ValueError('Invalid chunk size')
    if maximum is not None and (type(maximum) is not int or not 1<=maximum<=1000000):raise ValueError('Invalid row budget')
    pk=_integer_pk(query.model)
    stmt=query._select()
    if stmt._limit_clause is not None or stmt._offset_clause is not None or stmt._fetch_clause is not None:raise ValueError('Chunk query must not have limit or offset')
    stmt=stmt.order_by(None)
    high=query.session.scalar(select(func.max(pk)).select_from(query.model).where(pk.in_(stmt.with_only_columns(pk,maintain_column_froms=True))))
    if high is None:return
    last=None
    total=0
    while True:
        page=stmt.where(pk<=high)
        if last is not None:page=page.where(pk>last)
        limit=size if maximum is None else min(size,maximum-total+1)
        key_result=query.session.scalars(page.with_only_columns(pk,maintain_column_froms=True).distinct().order_by(pk.asc()).limit(limit))
        try:keys=list(key_result)
        finally:key_result.close()
        if not keys:return
        total+=len(keys)
        if maximum is not None and total>maximum:raise ValueError('Row budget exceeded')
        result=query.session.scalars(stmt.where(pk.in_(keys)).order_by(pk.asc()))
        try:rows=list(result.unique())
        finally:result.close()
        last=keys[-1]
        if rows:yield rows
        if last>=high or len(keys)<limit:return


def lazy_rows(query,size=100,*,maximum=None):
    from contextlib import closing
    with closing(chunks(query,size,maximum=maximum)) as pages:
        for page in pages:yield from page


@contextmanager
def savepoint(session):
    """Ensure SQLite has a real outer transaction before issuing SAVEPOINT."""
    connection=session.connection()
    if connection.dialect.name=='sqlite' and not connection.connection.driver_connection.in_transaction:
        connection.exec_driver_sql('BEGIN')
    with session.begin_nested() as owned:
        def prevent_commit(current_session):
            nested=current_session.get_nested_transaction()
            if nested is owned or nested is None:
                raise RuntimeError("Callback must not commit owned savepoint")
        event.listen(session,"before_commit",prevent_commit)
        try:
            yield session
            if not owned.is_active:
                raise RuntimeError("Callback ended its savepoint")
            if session.get_nested_transaction() is not owned:
                raise RuntimeError("Callback left a nested transaction open")
        finally:
            event.remove(session,"before_commit",prevent_commit)


def upsert(session,model,rows,*,update_fields):
    """Native primary-key upsert. Explicit fields; no implicit scope or observer calls."""
    mapper=inspect(model);table=mapper.local_table
    if mapper.persist_selectable is not table:raise ValueError('Expected a single-table model')
    if not isinstance(rows,(list,tuple)) or not 1<=len(rows)<=500 or any(not isinstance(r,dict) for r in rows):raise ValueError('Expected 1 to 500 rows')
    rows=tuple(dict(row) for row in rows)
    from itertools import islice
    from collections.abc import Mapping
    if isinstance(update_fields,(str,bytes,Mapping)):raise ValueError("Expected update field selection")
    try:updates=tuple(islice(iter(update_fields),501))
    except TypeError:raise ValueError("Expected update field selection") from None
    if len(updates)>500 or any(not isinstance(name,str) for name in updates):raise ValueError("Invalid update field selection")
    pks={c.key for c in table.primary_key};keys=set(rows[0])
    if not pks or not pks<=keys or not keys<=set(table.c.keys()) or any(set(r)!=keys or any(r[k] is None for k in pks) for r in rows) or not updates or len(set(updates))!=len(updates) or not set(updates)<=keys-pks:
        raise ValueError('Invalid upsert columns')
    identities=[tuple(r[k] for k in sorted(pks)) for r in rows]
    try:unique_count=len(set(identities))
    except TypeError:raise ValueError("Invalid primary key values") from None
    if unique_count!=len(identities):raise ValueError('Duplicate primary keys in batch')
    dialect=session.get_bind().dialect.name
    if dialect=='sqlite':from sqlalchemy.dialects.sqlite import insert
    elif dialect=='postgresql':from sqlalchemy.dialects.postgresql import insert
    elif dialect in ('mysql','mariadb'):
        # MySQL conflicts on any unique key: reject other unique constraints/indexes.
        inspector=inspect(session.connection())
        if any(isinstance(c,UniqueConstraint) for c in table.constraints) or any(i.unique for i in table.indexes) or inspector.get_unique_constraints(table.name,schema=table.schema) or any(i.get('unique') and i.get('name')!='PRIMARY' for i in inspector.get_indexes(table.name,schema=table.schema)):
            raise ValueError('MySQL primary-key upsert requires no additional unique keys')
        from sqlalchemy.dialects.mysql import insert
    else:raise ValueError('Unsupported upsert dialect')
    session.flush()
    stmt=insert(table).values(list(rows))
    if dialect in ('mysql','mariadb'):stmt=stmt.on_duplicate_key_update(**{k:stmt.inserted[k] for k in updates})
    else:stmt=stmt.on_conflict_do_update(index_elements=list(table.primary_key),set_={k:stmt.excluded[k] for k in updates})
    result=session.execute(stmt)
    result.close()
    session.expire_all()
    return len(rows)


class ReadRouting:
    """Explicit separate read sessions; no implicit failover or replication setup."""
    def __init__(self,primary,replicas=()):
        from collections.abc import Mapping
        from itertools import islice
        if not isinstance(primary,Database) or isinstance(replicas,(str,bytes,Mapping)):
            raise ValueError('Invalid database routing')
        try:replicas=tuple(islice(iter(replicas),9))
        except TypeError:raise ValueError('Invalid database routing') from None
        if len(replicas)>8 or any(not isinstance(db,Database) for db in replicas):
            raise ValueError('Invalid database routing')
        self.primary=primary;self.replicas=replicas

    @contextmanager
    def read(self,*,replica=0,consistent=False):
        if type(consistent) is not bool or type(replica) is not int or replica<0:raise ValueError('Invalid read routing')
        if consistent:
            if replica!=0:raise ValueError("Consistent reads cannot select a replica")
            db=self.primary
        elif not self.replicas:
            if replica!=0:raise ValueError("Unknown replica")
            db=self.primary
        elif replica>=len(self.replicas):raise ValueError('Unknown replica')
        else:db=self.replicas[replica]
        with db.Session() as session:
            # Prevent accidental ORM/DML writes; raw connection access remains trusted.
            def no_flush(*args):raise RuntimeError('Read session cannot flush')
            def only_select(state):
                if not state.is_select:raise RuntimeError('Read session accepts SELECT only')
            event.listen(session,'before_flush',no_flush)
            event.listen(session,'do_orm_execute',only_select)
            try:yield session
            finally:session.rollback()

    def write(self):return self.primary.transaction()


@dataclass
class QueryProfile:
    count: int=0
    failed: int=0
    total_ms: float=0.0
    slow: int=0


class QueryMonitor:
    """Context-local application query timings; never retain SQL or parameters.

    Successful framework-owned SQLite BEGIN statements are excluded. Failed
    statements, including failed transaction starts, remain observable.
    """
    def __init__(self,db,*,slow_ms=100):
        if type(slow_ms) is not int or not 0<=slow_ms<=3600000:raise ValueError('Invalid slow threshold')
        self.db,self.slow_ms=db,slow_ms;self.current=ContextVar('orm_profile',default=None)
        self.key='_pyweb_profile_'+str(id(self))
        self.listeners=[('before_cursor_execute',self.before),('after_cursor_execute',self.after),('handle_error',self.error)]
        for name,fn in self.listeners:event.listen(db.engine,name,fn)

    def before(self,conn,cursor,statement,parameters,context,executemany):
        profile=self.current.get()
        if profile is not None:
            internal_begin=(conn.dialect.name=='sqlite' and
                context.execution_options.get('_pyweb_internal_sqlite_begin') is True and
                statement in ('BEGIN','BEGIN IMMEDIATE','BEGIN EXCLUSIVE'))
            setattr(context,self.key,(profile,time.monotonic(),internal_begin))

    def finish(self,context,failed):
        marker=getattr(context,self.key,None)
        if marker is None:return
        setattr(context,self.key,None);profile,start,internal_begin=marker
        if internal_begin and not failed:return
        elapsed=(time.monotonic()-start)*1000
        profile.count+=1;profile.failed+=int(failed);profile.total_ms+=elapsed;profile.slow+=int(elapsed>=self.slow_ms)

    def after(self,conn,cursor,statement,parameters,context,executemany):self.finish(context,False)
    def error(self,context):self.finish(context.execution_context,True)

    @contextmanager
    def capture(self):
        profile=QueryProfile();token=self.current.set(profile)
        try:yield profile
        finally:self.current.reset(token)

    def __enter__(self):
        return self

    def __exit__(self,*exc):
        self.close()

    def close(self):
        for name,fn in self.listeners:
            if event.contains(self.db.engine,name,fn):event.remove(self.db.engine,name,fn)


def _valid_profile_timing(value):
    from math import isfinite
    if type(value) not in (int,float) or value<0:return False
    try:return isfinite(value)
    except OverflowError:return False


def query_profile_budget(profile,*,max_queries,max_failed=0,max_slow=None,max_total_ms=None):
    """Evaluate captured query metrics against explicit execution budgets."""
    from math import isfinite
    if not isinstance(profile,QueryProfile):raise TypeError("Expected QueryProfile")
    limits={"count":max_queries,"failed":max_failed,"slow":max_slow,"total_ms":max_total_ms}
    for key,value in limits.items():
        if value is None and key in ("slow","total_ms"):continue
        if key=="total_ms":
            if not _valid_profile_timing(value):raise ValueError("Invalid timing budget")
        elif type(value) is not int or value<0:raise ValueError("Invalid query budget")
    if any(type(getattr(profile,k)) is not int or getattr(profile,k)<0 for k in ("count","failed","slow")) or profile.failed>profile.count or profile.slow>profile.count or not _valid_profile_timing(profile.total_ms):
        raise ValueError("Invalid query profile")
    values={key:getattr(profile,key) for key in limits}
    exceeded=tuple(key for key,limit in limits.items() if limit is not None and values[key]>limit)
    return {"ready":not exceeded,"exceeded":exceeded,"observed":values,"limits":limits}

def compare_query_profiles(baseline, candidate, *, max_extra_queries=0, max_extra_ms=0):
    """Compare aggregate profiles without retaining SQL or parameter data."""
    from math import isfinite
    if type(max_extra_queries) is not int or max_extra_queries < 0:
        raise ValueError("Invalid query allowance")
    if not _valid_profile_timing(max_extra_ms):
        raise ValueError("Invalid timing allowance")
    for profile in (baseline, candidate):
        query_profile_budget(profile, max_queries=0)
    delta = {name: getattr(candidate, name) - getattr(baseline, name)
             for name in ("count", "failed", "slow", "total_ms")}
    regressions = tuple(name for name, limit in (
        ("count", max_extra_queries), ("failed", 0), ("slow", 0), ("total_ms", max_extra_ms)
    ) if delta[name] > limit)
    return {"ready": not regressions, "delta": delta, "regressions": regressions}

def merge_query_profiles(profiles):
    """Combine independent query measurements, validating each input."""
    if not isinstance(profiles,(list,tuple)) or len(profiles)>1000:
        raise ValueError("Invalid profile selection")
    result = QueryProfile()
    for profile in profiles:
        query_profile_budget(profile,max_queries=0)
        result.count += profile.count
        result.failed += profile.failed
        result.slow += profile.slow
        result.total_ms += profile.total_ms
    query_profile_budget(result,max_queries=0)
    return result

def query_profile_summary(profile):
    """Calculate aggregate latency and failure ratios without retaining queries."""
    query_profile_budget(profile, max_queries=0)
    return {"queries": profile.count,
            "average_ms": profile.total_ms / profile.count if profile.count else 0.0,
            "failure_rate": profile.failed / profile.count if profile.count else 0.0,
            "slow_rate": profile.slow / profile.count if profile.count else 0.0}

@contextmanager
def enforce_query_budget(monitor, **limits):
    """Capture a successful operation and raise when its query budget is exceeded."""
    if not isinstance(monitor,QueryMonitor):
        raise TypeError("Expected query monitor")
    query_profile_budget(QueryProfile(),**limits)
    with monitor.capture() as profile:
        yield profile
    report=query_profile_budget(profile,**limits)
    if not report["ready"]:
        raise RuntimeError("Query budget exceeded: "+", ".join(report["exceeded"]))
