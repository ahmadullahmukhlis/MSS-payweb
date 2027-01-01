from contextlib import contextmanager
from datetime import datetime, timezone
from sqlalchemy import create_engine, select, event, func, DateTime, inspect, update, delete
from sqlalchemy.orm import DeclarativeBase, sessionmaker, Mapped, mapped_column, selectinload
from sqlalchemy.pool import StaticPool
import sqlite3

class Model(DeclarativeBase):
    @classmethod
    def query(cls,session): return Query(cls,session)
    @classmethod
    def async_query(cls,session):
        from sqlalchemy.ext.asyncio import AsyncSession
        from .orm_async_query import AsyncQuery
        if not isinstance(session,AsyncSession):raise TypeError("Expected AsyncSession")
        return AsyncQuery(cls,session)

    @classmethod
    async def find_async(cls,session,identity):
        return await cls.async_query(session).find(identity)

    @classmethod
    async def create_async(cls,session,**data):
        from sqlalchemy.ext.asyncio import AsyncSession
        if not isinstance(session,AsyncSession) or not session.in_transaction():
            raise RuntimeError("Active AsyncSession transaction required")
        obj=cls(**data)
        session.add(obj)
        await session.flush()
        return obj

    async def save_async(self,session):
        from sqlalchemy.ext.asyncio import AsyncSession
        if not isinstance(session,AsyncSession) or not session.in_transaction():
            raise RuntimeError("Active AsyncSession transaction required")
        session.add(self)
        await session.flush()
        return self

    async def refresh_async(self,session,*names):
        from sqlalchemy.ext.asyncio import AsyncSession
        from .model_lifecycle import _selected_columns
        if not isinstance(session,AsyncSession):raise TypeError("Expected AsyncSession")
        state=inspect(self)
        if state.session is not session.sync_session or not state.persistent or self in session.deleted:
            raise ValueError("Expected attached persistent model")
        fields=list(_selected_columns(self,names)) if names else None
        await session.refresh(self,attribute_names=fields)
        return self

    async def delete_async(self,session,*,force=False):
        from sqlalchemy.ext.asyncio import AsyncSession
        if type(force) is not bool:raise ValueError("Invalid force flag")
        if not isinstance(session,AsyncSession) or not session.in_transaction():
            raise RuntimeError("Active AsyncSession transaction required")
        from .model_lifecycle import _active
        _active(self,session.sync_session)
        if isinstance(self,SoftDeletes) and not force:
            self.deleted_at=datetime.now(timezone.utc)
        else:
            await session.delete(self)
        await session.flush()

    @classmethod
    def find(cls,session,id): return cls.query(session).where_key(id).first()
    @classmethod
    def create(cls,session,**data):
        obj=cls(**data); session.add(obj); session.flush(); return obj
    def save(self,session):
        session.add(self); session.flush(); return self
    def delete(self,session,*,force=False):
        if type(force) is not bool:raise ValueError("Invalid force flag")
        if isinstance(self,SoftDeletes):
            from .model_lifecycle import _active
            if not session.in_transaction():raise RuntimeError("Active transaction required")
            _active(self,session)
            if not force:
                self.deleted_at=datetime.now(timezone.utc)
                session.flush()
                return
        session.delete(self); session.flush()
    def to_dict(self,*,include=None,loaded_only=False):
        if type(loaded_only) is not bool:raise ValueError("Invalid serialization policy")
        hidden=set(getattr(self,'__hidden__',())) | {'password_hash','digest','secret'}
        state=inspect(self)
        if include is not None:
            from itertools import islice
            from collections.abc import Mapping
            if isinstance(include,(str,bytes,Mapping)):raise ValueError("Expected field inventory")
            try:include=tuple(islice(iter(include),1001))
            except TypeError:raise ValueError("Expected field inventory") from None
            if len(include)>1000 or any(not isinstance(k,str) for k in include):raise ValueError("Invalid field inventory")
            include=frozenset(include)
        return {a.key:getattr(self,a.key) for a in state.mapper.column_attrs if a.key not in hidden and (include is None or a.key in include) and (not loaded_only or a.key not in state.unloaded)}

    def fill(self,values,*,allowed):
        from .model_lifecycle import fill
        return fill(self,values,allowed=allowed)
    def is_dirty(self,*names):
        from .model_lifecycle import is_dirty
        return is_dirty(self,*names)
    def is_clean(self,*names):
        from .model_lifecycle import is_clean
        return is_clean(self,*names)
    def dirty_values(self):
        from .model_lifecycle import dirty_values
        return dirty_values(self)
    def original_values(self):
        from .model_lifecycle import original_values
        return original_values(self)
    def refresh(self,session):
        from .model_lifecycle import refresh
        return refresh(self,session)
    def fresh(self,session):
        from .model_lifecycle import fresh
        return fresh(self,session)
    def refresh_fields(self,session,*names):
        from .model_lifecycle import refresh_fields
        return refresh_fields(self,session,names)
    def expire_fields(self,session,*names):
        from .model_lifecycle import expire_fields
        return expire_fields(self,session,names)
    def loaded_snapshot(self,*names):
        from .model_lifecycle import loaded_snapshot
        return loaded_snapshot(self,names)
    def identity(self):
        from .model_lifecycle import identity
        return identity(self)

    def is_persistent(self):
        from .model_lifecycle import is_persistent
        return is_persistent(self)

    def is_pending(self):
        from .model_lifecycle import is_pending
        return is_pending(self)

    def is_transient(self):
        from .model_lifecycle import is_transient
        return is_transient(self)

    def is_detached(self):
        from .model_lifecycle import is_detached
        return is_detached(self)

    def is_deleted(self):
        from .model_lifecycle import is_deleted
        return is_deleted(self)

    def changed_fields(self):
        from .model_lifecycle import changed_fields
        return changed_fields(self)

    def field_history(self,name):
        from .model_lifecycle import field_history
        return field_history(self,name)

    def loaded_fields(self):
        from .model_lifecycle import loaded_fields
        return loaded_fields(self)

    def unloaded_fields(self):
        from .model_lifecycle import unloaded_fields
        return unloaded_fields(self)

    def lifecycle_state(self):
        from .model_lifecycle import lifecycle_state
        return lifecycle_state(self)
    def selected_history(self,*names):
        from .model_lifecycle import selected_history
        return selected_history(self,names)

    def loaded_field_changes(self,*names):
        from .model_lifecycle import loaded_field_changes
        return loaded_field_changes(self,names)

    def require_loaded_fields(self,*names):
        from .model_lifecycle import require_loaded_fields
        return require_loaded_fields(self,names)

    def compare_loaded_snapshot(self,expected):
        from .model_lifecycle import compare_loaded_snapshot
        return compare_loaded_snapshot(self,expected)

    def fill_if_unchanged(self,expected,values,*,allowed):
        from .model_lifecycle import fill_if_unchanged
        return fill_if_unchanged(self,expected,values,allowed=allowed)

    def persistent_identity_dict(self):
        from .model_lifecycle import persistent_identity_dict
        return persistent_identity_dict(self)

    @classmethod
    def mapped_columns(cls):
        return tuple(attr.key for attr in inspect(cls).column_attrs)

    @classmethod
    def primary_key_names(cls):
        mapper=inspect(cls)
        return tuple(mapper.get_property_by_column(c).key for c in mapper.primary_key)

    @classmethod
    def relationship_names(cls):
        return tuple(inspect(cls).relationships.keys())

    def relation_is_loaded(self,name):
        state=inspect(self)
        if not isinstance(name,str) or name not in state.mapper.relationships:
            raise ValueError("Unknown relationship")
        return name not in state.unloaded

    def loaded_relations(self):
        state=inspect(self)
        return tuple(k for k in state.mapper.relationships.keys() if k not in state.unloaded)

    def unloaded_relations(self):
        state=inspect(self)
        return tuple(k for k in state.mapper.relationships.keys() if k in state.unloaded)

    def get_loaded_relation(self,name):
        if not self.relation_is_loaded(name):
            raise ValueError("Relationship is not loaded")
        return inspect(self).attrs[name].loaded_value

    def require_loaded_relations(self,*names):
        if not names or len(names)>16:raise ValueError("Invalid relationship selection")
        for name in names:self.get_loaded_relation(name)
        return self

    @classmethod
    def relation_target(cls,name):
        mapper=inspect(cls)
        if not isinstance(name,str) or name not in mapper.relationships:raise ValueError("Unknown relationship")
        return mapper.relationships[name].mapper.class_

    @classmethod
    def relation_is_collection(cls,name):
        cls.relation_target(name)
        return bool(inspect(cls).relationships[name].uselist)

    def load_relations(self,session,*names):
        from .model_lifecycle import _active
        from .relationships import related_loader
        _active(self,session)
        if not 1<=len(names)<=16:raise ValueError("Invalid relationship selection")
        options=[related_loader(type(self),name) for name in names]
        query=type(self).query(session).where_key(self.identity()[0] if len(self.identity())==1 else self.identity())
        session.flush()
        row=query._new(query.statement.options(*options).execution_options(populate_existing=True)).first()
        if row is None:raise LookupError("Model is outside active scope")
        return row

    def load_missing_relations(self,session,*names):
        from .model_lifecycle import _active
        _active(self,session)
        if not 1<=len(names)<=16:raise ValueError("Invalid relationship selection")
        missing=[name for name in names if not self.relation_is_loaded(name)]
        return self.load_relations(session,*missing) if missing else self

    async def load_relations_async(self,session,*names):
        self._require_async_transaction(session)
        return await session.run_sync(lambda sync:self.load_relations(sync,*names))

    async def load_missing_relations_async(self,session,*names):
        self._require_async_transaction(session)
        return await session.run_sync(lambda sync:self.load_missing_relations(sync,*names))

    @classmethod
    def compare_and_update(cls,session,identity,expected,values,*,allowed):
        """Atomically compare database fields and update a single scoped row.

        This bulk operation bypasses model hooks; the caller owns the transaction.
        """
        from .model_lifecycle import _allowed_fields,_fields
        from .orm_tools import column
        from sqlalchemy import update
        if not session.in_transaction():
            raise RuntimeError("Active transaction required")
        allowed=_allowed_fields(allowed)
        _fields(cls,expected,allowed)
        _fields(cls,values,allowed)
        if not expected or not values:raise ValueError("Expected comparison and update fields")
        mapper=inspect(cls)
        if mapper.persist_selectable is not mapper.local_table:
            raise ValueError("Expected single-table model")
        protected=set(cls.primary_key_names()) | {"deleted_at"}
        if protected.intersection(values):raise ValueError("Protected update fields")
        query=cls.query(session).where_key(identity)
        keys=mapper.primary_key
        from sqlalchemy import tuple_
        key_expression=keys[0] if len(keys)==1 else tuple_(*keys)
        scoped=query._select().order_by(None).with_only_columns(*keys,maintain_column_froms=True)
        condition=key_expression.in_(scoped)
        checks=[column(cls,name).is_not_distinct_from(value) for name,value in expected.items()]
        session.flush()
        result=session.execute(update(cls).where(condition,*checks).values(**values).execution_options(synchronize_session=False))
        try:affected=result.rowcount
        finally:result.close()
        if affected not in (0,1):raise RuntimeError("Unexpected affected row count")
        session.expire_all()
        return affected==1

    @classmethod
    async def compare_and_update_async(cls,session,identity,expected,values,*,allowed):
        cls._require_async_transaction(session)
        return await session.run_sync(lambda sync:cls.compare_and_update(sync,identity,expected,values,allowed=allowed))

    def to_resource_dict(self,*,fields,relations=None):
        """Serialize explicit mapped fields and already-loaded relations without implicit SQL.

        Relations map direct names to nested field/relations specifications.
        """
        from .model_serialization import resource_dict
        return resource_dict(self,fields=fields,relations=relations)

    def discard_changes(self,session,*names):
        """Discard unflushed changes to selected mapped columns."""
        from .model_lifecycle import _active,_selected_columns
        _active(self,session)
        fields=list(_selected_columns(self,names)) if names else list(self.changed_fields())
        if fields:session.expire(self,fields)
        return self

    async def discard_changes_async(self,session,*names):
        self._require_async_transaction(session)
        return await session.run_sync(lambda sync:self.discard_changes(sync,*names))

    def relation_history(self,name):
        """Inspect relationship changes without triggering a lazy load."""
        if not self.relation_is_loaded(name):
            raise ValueError("Relationship is not loaded")
        history=inspect(self).attrs[name].history
        return {"added":tuple(history.added),"deleted":tuple(history.deleted),"unchanged":tuple(history.unchanged)}

    def relation_is_dirty(self,name):
        history=self.relation_history(name)
        return bool(history["added"] or history["deleted"])

    def replicate(self,*,allowed,overrides=None):
        from .model_lifecycle import replicate
        return replicate(self,allowed=allowed,overrides=overrides)
    def trashed(self):
        from .model_lifecycle import trashed
        return trashed(self)
    @classmethod
    def first_or_new(cls,session,match,defaults=None,*,allowed):
        from .model_lifecycle import first_or_new
        return first_or_new(cls,session,match,defaults,allowed=allowed)
    @classmethod
    def first_or_create(cls,session,match,defaults=None,*,allowed):
        from .model_lifecycle import first_or_create
        return first_or_create(cls,session,match,defaults,allowed=allowed)
    @classmethod
    def create_or_first(cls,session,match,defaults=None,*,allowed):
        from .model_lifecycle import create_or_first
        return create_or_first(cls,session,match,defaults,allowed=allowed)

    @classmethod
    def update_or_create(cls,session,match,values,*,allowed):
        from .model_lifecycle import update_or_create
        return update_or_create(cls,session,match,values,allowed=allowed)

    @staticmethod
    def _require_async_transaction(session):
        from sqlalchemy.ext.asyncio import AsyncSession
        if not isinstance(session,AsyncSession) or not session.in_transaction():
            raise RuntimeError("Active AsyncSession transaction required")

    @classmethod
    async def first_or_new_async(cls,session,match,defaults=None,*,allowed):
        cls._require_async_transaction(session)
        from .model_lifecycle import first_or_new
        return await session.run_sync(lambda sync: first_or_new(cls,sync,match,defaults,allowed=allowed))

    @classmethod
    async def first_or_create_async(cls,session,match,defaults=None,*,allowed):
        cls._require_async_transaction(session)
        from .model_lifecycle import first_or_create
        return await session.run_sync(lambda sync: first_or_create(cls,sync,match,defaults,allowed=allowed))

    @classmethod
    async def create_or_first_async(cls,session,match,defaults=None,*,allowed):
        cls._require_async_transaction(session)
        from .model_lifecycle import create_or_first
        return await session.run_sync(lambda sync: create_or_first(cls,sync,match,defaults,allowed=allowed))

    @classmethod
    async def update_or_create_async(cls,session,match,values,*,allowed):
        cls._require_async_transaction(session)
        from .model_lifecycle import update_or_create
        return await session.run_sync(lambda sync: update_or_create(cls,sync,match,values,allowed=allowed))

    async def fresh_async(self,session):
        self._require_async_transaction(session)
        from .model_lifecycle import fresh
        return await session.run_sync(lambda sync: fresh(self,sync))

    async def expire_fields_async(self,session,*names):
        self._require_async_transaction(session)
        from .model_lifecycle import expire_fields
        return await session.run_sync(lambda sync: expire_fields(self,sync,names))

    async def fill_and_save_async(self,session,values,*,allowed):
        self._require_async_transaction(session)
        from .model_lifecycle import _active
        _active(self,session.sync_session)
        self.fill(values,allowed=allowed)
        await session.flush()
        return self

    async def save_if_unchanged_async(self,session,expected,values,*,allowed):
        self._require_async_transaction(session)
        from .model_lifecycle import _active
        _active(self,session.sync_session)
        if not self.fill_if_unchanged(expected,values,allowed=allowed):
            return False
        await session.flush()
        return True

    async def replicate_async(self,session,*,allowed,overrides=None):
        self._require_async_transaction(session)
        from .model_lifecycle import _active
        _active(self,session.sync_session)
        return await session.run_sync(lambda sync: self.replicate(allowed=allowed,overrides=overrides))

    @classmethod
    async def find_many_async(cls,session,identities):
        return await cls.async_query(session).find_many(identities)

    @classmethod
    async def find_or_fail_async(cls,session,identity):
        return await cls.async_query(session).find_or_fail(identity)


class SoftDeletes:
    deleted_at:Mapped[datetime|None]=mapped_column(DateTime(timezone=True),nullable=True,default=None)
    def restore(self,session):
        from .model_lifecycle import _active
        if not session.in_transaction():raise RuntimeError("Active transaction required")
        _active(self,session)
        self.deleted_at=None
        session.flush()
    async def restore_async(self,session):
        from sqlalchemy.ext.asyncio import AsyncSession
        if not isinstance(session,AsyncSession) or not session.in_transaction():raise RuntimeError("Active AsyncSession transaction required")
        from .model_lifecycle import _active
        _active(self,session.sync_session)
        self.deleted_at=None
        await session.flush()

class Timestamps:
    def touch(self,session,*,at=None):
        """Persist an explicit UTC update timestamp on an attached model."""
        from .model_lifecycle import _active
        _active(self,session)
        if not session.in_transaction():raise RuntimeError("Active transaction required")
        at=datetime.now(timezone.utc) if at is None else at
        if not isinstance(at,datetime) or at.utcoffset() is None:raise ValueError("Expected timezone-aware datetime")
        self.updated_at=at.astimezone(timezone.utc)
        session.flush()
        return self

    async def touch_async(self,session,*,at=None):
        from sqlalchemy.ext.asyncio import AsyncSession
        if not isinstance(session,AsyncSession) or not session.in_transaction():
            raise RuntimeError("Active AsyncSession transaction required")
        return await session.run_sync(lambda sync:self.touch(sync,at=at))

    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=lambda:datetime.now(timezone.utc))
    updated_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=lambda:datetime.now(timezone.utc),onupdate=lambda:datetime.now(timezone.utc))

class Query:
    def __init__(self,model,session,statement=None,*,include_deleted=False):
        self.model=model; self.session=session; self.statement=select(model) if statement is None else statement; self.include_deleted=include_deleted
    def _new(self,stmt,**kw): return Query(self.model,self.session,stmt,include_deleted=kw.get('include_deleted',self.include_deleted))
    def _select(self):
        from .orm_tools import global_predicates
        stmt=self.statement.where(*global_predicates(self.model,self.session))
        return stmt.where(self.model.deleted_at.is_(None)) if issubclass(self.model,SoftDeletes) and not self.include_deleted else stmt
    def where_key(self,identity):
        """Filter using mapped primary-key columns, including composite keys."""
        columns=tuple(inspect(self.model).primary_key)
        values=tuple(identity) if isinstance(identity,(tuple,list)) else (identity,)
        if len(values)!=len(columns) or any(value is None for value in values):
            raise ValueError("Invalid primary key identity")
        return self.filter(*(column==value for column,value in zip(columns,values,strict=True)))

    def where_keys(self,identities):
        """Filter by a bounded list of single or composite primary keys."""
        from sqlalchemy import and_,or_,false
        if not isinstance(identities,(list,tuple)) or len(identities)>500:
            raise ValueError("Invalid primary key selection")
        columns=tuple(inspect(self.model).primary_key)
        if len(identities)*len(columns)>500:
            raise ValueError("Identity parameter budget exceeded")
        predicates=[]
        for identity in identities:
            values=tuple(identity) if isinstance(identity,(tuple,list)) else (identity,)
            if len(values)!=len(columns) or any(value is None for value in values):
                raise ValueError("Invalid primary key identity")
            predicates.append(and_(*(column==value for column,value in zip(columns,values,strict=True))))
        return self.filter(or_(*predicates) if predicates else false())

    def where_keys_not(self,identities):
        """Exclude a bounded set of complete primary-key identities."""
        from sqlalchemy import and_,or_
        if not isinstance(identities,(list,tuple)) or len(identities)>500:
            raise ValueError("Invalid primary key selection")
        columns=tuple(inspect(self.model).primary_key)
        if len(identities)*len(columns)>500:
            raise ValueError("Identity parameter budget exceeded")
        predicates=[]
        for identity in identities:
            values=tuple(identity) if isinstance(identity,(tuple,list)) else (identity,)
            if len(values)!=len(columns) or any(value is None for value in values):
                raise ValueError("Invalid primary key identity")
            predicates.append(and_(*(column==value for column,value in zip(columns,values,strict=True))))
        return self.filter(~or_(*predicates)) if predicates else self

    def where_key_not(self,identity):
        """Exclude a single mapped identity, including composite primary keys."""
        from sqlalchemy import and_
        columns=tuple(inspect(self.model).primary_key)
        values=tuple(identity) if isinstance(identity,(tuple,list)) else (identity,)
        if len(values)!=len(columns) or any(value is None for value in values):
            raise ValueError("Invalid primary key identity")
        return self.filter(~and_(*(column==value for column,value in zip(columns,values,strict=True))))

    def where(self,column,value):
        from .orm_tools import column as mapped_column
        return self.filter(mapped_column(self.model,column)==value)
    def where_in(self,column,values):
        from .orm_tools import column as mapped_column
        from sqlalchemy.sql import Select
        from sqlalchemy.sql.selectable import ScalarSelect
        if isinstance(values,(Select,ScalarSelect)):
            statement=values.element if isinstance(values,ScalarSelect) else values
            if len(statement.selected_columns)!=1:raise ValueError("Expected one membership column")
        elif not isinstance(values,(tuple,list)) or len(values)>1000 or any(value is None for value in values):
            raise ValueError("Invalid membership values")
        return self.filter(mapped_column(self.model,column).in_(values))
    def where_null(self,column):
        from .orm_tools import column as mapped_column
        return self.filter(mapped_column(self.model,column).is_(None))
    def filter(self,*expressions): return self._new(self.statement.where(*expressions))
    def with_trashed(self): return self._new(self.statement,include_deleted=True)
    def count_trashed(self):
        return self.only_trashed().count()

    def get_trashed(self,*,maximum=1000):
        return self.only_trashed().bounded_get(maximum)

    def find_trashed(self,identity):
        return self.only_trashed().where_key(identity).first()

    def trashed_exists(self):
        return bool(self.only_trashed().exists())

    def only_trashed(self):
        if not issubclass(self.model,SoftDeletes): raise ValueError('Model does not use SoftDeletes')
        return self.with_trashed().filter(self.model.deleted_at.is_not(None))
    def with_related(self,*names):
        """Eager load validated nested paths, excluding soft-deleted targets."""
        from .relationships import related_loader
        if not 1<=len(names)<=16 or any(not isinstance(name,str) for name in names) or len(set(names))!=len(names):
            raise ValueError("Invalid relationship selection")
        return self._new(self.statement.options(*(related_loader(self.model,name) for name in names)))

    def with_related_trashed(self,*names):
        """Explicitly include soft-deleted related records, not deleted parents."""
        from .relationships import related_loader
        if not 1<=len(names)<=16 or any(not isinstance(name,str) for name in names) or len(set(names))!=len(names):
            raise ValueError("Invalid relationship selection")
        return self._new(self.statement.options(*(related_loader(self.model,name,include_deleted=True) for name in names)))
    def where_has(self,name,*criteria,include_deleted=False):
        from .relationships import related_predicate
        return self.filter(related_predicate(self.model,name,criteria,include_deleted=include_deleted))
    def where_doesnt_have(self,name,*criteria,include_deleted=False):
        from .relationships import related_predicate
        return self.filter(~related_predicate(self.model,name,criteria,include_deleted=include_deleted))
    def with_scoped_related(self,name,*criteria,include_deleted=False):
        from .relationships import related_loader
        return self._new(self.statement.options(related_loader(self.model,name,criteria,include_deleted=include_deleted)))
    def with_where_has(self,name,*criteria,include_deleted=False):
        """Filter parents and load only the matching, globally scoped relation."""
        from .relationships import related_filter_loader
        condition,loader=related_filter_loader(self.model,name,criteria,session=self.session,include_deleted=include_deleted)
        return self._new(self.statement.where(condition).options(loader).execution_options(populate_existing=True))
    def where_between(self,column,lower,upper):
        if column not in inspect(self.model).column_attrs: raise ValueError('Unknown mapped column')
        return self.filter(getattr(self.model,column).between(lower,upper))
    def where_not_null(self,column):
        if column not in inspect(self.model).column_attrs: raise ValueError('Unknown mapped column')
        return self.filter(getattr(self.model,column).is_not(None))
    def where_any_related(self,*names,include_deleted=False):
        from sqlalchemy import or_
        from .relationships import related_predicate
        if not 1<=len(names)<=16:raise ValueError("Invalid relationship selection")
        return self.filter(or_(*(related_predicate(self.model,name,include_deleted=include_deleted) for name in names)))

    def where_all_related(self,*names,include_deleted=False):
        from .relationships import related_predicate
        if not 1<=len(names)<=16:raise ValueError("Invalid relationship selection")
        return self.filter(*(related_predicate(self.model,name,include_deleted=include_deleted) for name in names))

    def where_no_related(self,*names,include_deleted=False):
        from .relationships import related_predicate
        if not 1<=len(names)<=16:raise ValueError("Invalid relationship selection")
        return self.filter(*(~related_predicate(self.model,name,include_deleted=include_deleted) for name in names))

    def related_exists(self,name,*criteria,include_deleted=False):
        return bool(self.where_has(name,*criteria,include_deleted=include_deleted).exists())

    def where_has_mapped(self,criteria,*,include_deleted=False,match_all=True):
        from collections.abc import Mapping
        from sqlalchemy import and_,or_
        from .relationships import related_predicate
        if not isinstance(criteria,Mapping) or not 1<=len(criteria)<=16 or type(match_all) is not bool:
            raise ValueError("Invalid relationship criteria")
        expressions=[]
        for name,conditions in criteria.items():
            if not isinstance(conditions,(tuple,list)) or len(conditions)>16:raise ValueError("Invalid relationship predicates")
            expressions.append(related_predicate(self.model,name,conditions,include_deleted=include_deleted))
        return self.filter((and_ if match_all else or_)(*expressions))

    def where_related_count(self,name,comparison,count,*,predicate=None,include_deleted=False):
        from .relation_stats import count_predicate
        return self.filter(count_predicate(self.model,name,comparison,count,predicate=predicate,include_deleted=include_deleted))
    def relation_stats(self,**stats):
        from .relation_stats import relation_stats
        return relation_stats(self,stats)
    def order_by(self,column,descending=False):
        from .orm_tools import column as mapped_column
        if type(descending) is not bool:raise ValueError("Invalid ordering direction")
        attr=mapped_column(self.model,column)
        return self._new(self.statement.order_by(attr.desc() if descending else attr.asc()))
    def limit(self,n):
        if type(n) is not int or not 0<=n<2**63: raise ValueError('Invalid limit')
        return self._new(self.statement.limit(n))
    def select_only(self,*names):
        from sqlalchemy.orm import load_only
        from .orm_tools import column
        hidden=set(getattr(self.model,"__hidden__",())) | {"password_hash","digest","secret"}
        if not 1<=len(names)<=64 or any(not isinstance(n,str) or n in hidden for n in names) or len(set(names))!=len(names):
            raise ValueError("Invalid visible projection")
        return self._new(self.statement.options(load_only(*(column(self.model,n) for n in names),raiseload=True)))

    def without_lazy_relationships(self):
        from sqlalchemy.orm import raiseload
        return self._new(self.statement.options(raiseload("*")))

    def lock_for_update(self,*,nowait=False,skip_locked=False):
        """Request an exclusive row lock on a supported transaction backend."""
        return self._row_lock(read=False,nowait=nowait,skip_locked=skip_locked)

    def shared_lock(self,*,nowait=False,skip_locked=False):
        return self._row_lock(read=True,nowait=nowait,skip_locked=skip_locked)

    def _row_lock(self,*,read,nowait,skip_locked):
        if type(nowait) is not bool or type(skip_locked) is not bool or (nowait and skip_locked):
            raise ValueError("Invalid lock options")
        if not self.session.in_transaction():
            raise RuntimeError("Active transaction required")
        if self.session.get_bind(mapper=self.model).dialect.name != "postgresql":
            raise NotImplementedError("Row locking currently supported on PostgreSQL only")
        return self._new(self.statement.with_for_update(read=read,nowait=nowait,skip_locked=skip_locked))

    def populate_existing(self):
        """Refresh selected identity-map instances from the query result."""
        return self._new(self.statement.execution_options(populate_existing=True))

    def without_autoflush(self):
        """Execute this query without automatically flushing pending changes."""
        return self._new(self.statement.execution_options(autoflush=False))

    def resource_rows(self,*,fields,relations=None,maximum=1000):
        """Serialize bounded model results using explicit loaded resource fields."""
        from .model_serialization import resource_selection,resource_collection
        fields,relations=resource_selection(self.model,fields,relations)
        return resource_collection(self.bounded_get(maximum),model=self.model,fields=fields,relations=relations)

    def get(self):
        rows=self.session.scalars(self._select()).unique()
        try:return list(rows)
        finally:rows.close()
    def first(self):
        from .query_extensions import _single_result_limit
        stmt=self._select()
        limit=_single_result_limit(stmt,1)
        if not limit:return None
        result=self.session.scalars(stmt.limit(limit))
        try:return result.first()
        finally:result.close()
    def count(self):
        statement=self._select()
        if all(getattr(statement,key) is None for key in ("_limit_clause","_offset_clause","_fetch_clause")):
            statement=statement.order_by(None)
        return self.session.scalar(select(func.count()).select_from(statement.subquery()))
    def count_models(self):
        """Count distinct mapped identities within the current query window."""
        keys=tuple(inspect(self.model).primary_key)
        stmt=self._select()
        if all(getattr(stmt,key) is None for key in ("_limit_clause","_offset_clause","_fetch_clause")):
            stmt=stmt.order_by(None)
        source=stmt.subquery()
        projected=[source.corresponding_column(key) for key in keys]
        if any(key is None for key in projected):raise ValueError("Model identity not projected")
        identities=select(*projected).distinct().subquery()
        return self.session.scalar(select(func.count()).select_from(identities))
    def exists(self): return self.session.scalar(select(self._select().exists()))
    def paginate(self,page=1,per_page=20):
        if type(page) is not int or type(per_page) is not int or not 1<=page<2**63 or not 1<=per_page<=100 or (page-1)*per_page>=2**63: raise ValueError('Invalid pagination')
        if any(getattr(self.statement,key) is not None for key in ("_limit_clause","_offset_clause","_fetch_clause")):
            raise ValueError("Pagination requires an unwindowed query")
        return self._new(self.statement.order_by(*inspect(self.model).primary_key).offset((page-1)*per_page).limit(per_page)).get()
    def page(self,page=1,per_page=20):
        items=self.paginate(page,per_page); total=self.count(); return {'data':items,'total':total,'page':page,'per_page':per_page,'last_page':(total+per_page-1)//per_page}
    def page_models(self,page=1,per_page=20,*,descending=False):
        """Page distinct identities in primary-key order, independent of join multiplicity."""
        result,_=self._page_model_selection(page,per_page,descending=descending)
        return result

    def _page_model_selection(self,page,per_page,*,descending=False):
        if type(page) is not int or type(per_page) is not int or not 1<=page<2**63 or not 1<=per_page<=100 or (page-1)*per_page>=2**63:
            raise ValueError("Invalid pagination")
        if any(getattr(self.statement,key) is not None for key in ("_limit_clause","_offset_clause","_fetch_clause")):
            raise ValueError("Pagination requires an unwindowed query")
        if type(descending) is not bool:raise ValueError("Invalid page direction")
        keys=tuple(inspect(self.model).primary_key)
        ordering=tuple(key.desc() for key in keys) if descending else keys
        if per_page*len(keys)>500:raise ValueError("Identity parameter budget exceeded")
        scoped=self._select()
        statement=scoped.order_by(None).with_only_columns(*keys,maintain_column_froms=True).distinct().order_by(*ordering)
        result=self.session.execute(statement.offset((page-1)*per_page).limit(per_page+1))
        try:identities=[tuple(row) for row in result.all()]
        finally:result.close()
        selected=identities[:per_page]
        if not selected:return {"data":[],"page":page,"per_page":per_page,"has_more":False},None
        from sqlalchemy import and_,or_
        condition=or_(*(and_(*(key==value for key,value in zip(keys,row,strict=True))) for row in selected))
        result=self.session.scalars(scoped.where(condition).order_by(None).order_by(*ordering))
        try:items=result.unique().all()
        finally:result.close()
        return {"data":items,"page":page,"per_page":per_page,"has_more":len(identities)>per_page},selected[-1]

    def cursor_page_models(self,*,after=None,before=None,per_page=20,descending=False):
        """Read a distinct model page after a complete primary-key identity."""
        query=self
        keys=tuple(inspect(self.model).primary_key)
        if after is not None:
            values=tuple(after) if isinstance(after,(tuple,list)) else (after,)
            if len(values)!=len(keys) or any(value is None for value in values):
                raise ValueError("Invalid identity cursor")
            from sqlalchemy import and_,or_
            query=self.filter(or_(*(and_(*(keys[j]==values[j] for j in range(i)),key>values[i])
                                    for i,key in enumerate(keys))))
        if before is not None:
            values=tuple(before) if isinstance(before,(tuple,list)) else (before,)
            if len(values)!=len(keys) or any(value is None for value in values):
                raise ValueError("Invalid identity cursor")
            from sqlalchemy import and_,or_
            query=query.filter(or_(*(and_(*(keys[j]==values[j] for j in range(i)),key<values[i])
                                     for i,key in enumerate(keys))))
        result,boundary=query._page_model_selection(1,per_page,descending=descending)
        rows=result["data"]
        cursor=boundary if result["has_more"] else None
        return {"data":rows,"per_page":per_page,"has_more":result["has_more"],"next_cursor":cursor}

    def resource_cursor_page_models(self,*,after=None,before=None,per_page=20,fields,relations=None,descending=False):
        """Serialize a distinct cursor page without implicit lazy reads."""
        from .model_serialization import resource_selection,resource_collection
        fields,relations=resource_selection(self.model,fields,relations)
        result=self.cursor_page_models(after=after,before=before,per_page=per_page,descending=descending)
        result["data"]=resource_collection(result["data"],model=self.model,fields=fields,relations=relations)
        return result

    def paginate_models(self,page=1,per_page=20,*,descending=False):
        """Page distinct mapped identities with total and last-page metadata."""
        result=self.page_models(page,per_page,descending=descending)
        total=self.count_models()
        result.update(total=total,last_page=max(1,(total+per_page-1)//per_page))
        return result

    def resource_page_models(self,page=1,per_page=20,*,fields,relations=None,descending=False):
        """Serialize a distinct-identity page, including its total model count."""
        from .model_serialization import resource_selection,resource_collection
        fields,relations=resource_selection(self.model,fields,relations)
        result=self.paginate_models(page,per_page,descending=descending)
        result["data"]=resource_collection(result["data"],model=self.model,fields=fields,relations=relations)
        return result

    def resource_page(self,page=1,per_page=20,*,fields,relations=None):
        """Return explicitly serialized records with deterministic pagination."""
        if any(getattr(self.statement,k) is not None for k in ("_limit_clause","_offset_clause","_fetch_clause")):
            raise ValueError("Resource pagination requires an unwindowed query")
        from .model_serialization import resource_selection,resource_collection
        fields,relations=resource_selection(self.model,fields,relations)
        result=self.page(page,per_page)
        result["data"]=resource_collection(result["data"],model=self.model,fields=fields,relations=relations)
        result["has_more"]=page<result["last_page"]
        return result

    def scope(self,name,*args,**kwargs):
        from .orm_tools import local_scope
        return local_scope(self,name,*args,**kwargs)
    def chunks(self,size=100,*,maximum=None):
        from .orm_tools import chunks
        return chunks(self,size,maximum=maximum)
    def lazy(self,size=100,*,maximum=None):
        from .orm_tools import lazy_rows
        return lazy_rows(self,size,maximum=maximum)
    def where_any(self,*expressions):
        from sqlalchemy import or_
        from .orm_tools import predicate
        if not 1<=len(expressions)<=100:raise ValueError('Expected predicates (1 to 100)')
        return self.filter(or_(*(predicate(e) for e in expressions)))
    def pluck(self,column):
        from .orm_tools import column as mapped_column
        stmt=self._select().with_only_columns(mapped_column(self.model,column),maintain_column_froms=True)
        rows=self.session.scalars(stmt)
        try:return list(rows)
        finally:rows.close()

    def pluck_map(self,value_column,key_column,*,maximum=None):
        """Project mapped columns; optionally enforce a strict result budget."""
        if maximum is not None and (type(maximum) is not int or not 1<=maximum<=10000):
            raise ValueError("Invalid projection budget")
        from .orm_tools import column
        value=column(self.model,value_column)
        key=column(self.model,key_column)
        stmt=self._select().with_only_columns(key,value,maintain_column_froms=True)
        result={}
        if maximum is not None:
            from .database_async_session import _bounded_select
            stmt=_bounded_select(stmt,maximum)
            if stmt._limit_clause.value==0:return {}
        rows=self.session.execute(stmt)
        try:
            for identity,selected in rows:
                if maximum is not None and len(result)>=maximum:
                    raise ValueError("Projection budget exceeded")
                try:duplicate=identity in result
                except TypeError:raise ValueError("Unhashable projection key") from None
                if duplicate:raise ValueError("Duplicate projection key")
                result[identity]=selected
            return result
        finally:rows.close()

    def where_not_in(self,column,values):
        from .query_extensions import where_not_in
        return where_not_in(self,column,values)
    def where_not_between(self,column,lower,upper):
        from .query_extensions import where_not_between
        return where_not_between(self,column,lower,upper)
    def where_like(self,column,pattern,*,insensitive=False):
        from .query_extensions import where_like
        return where_like(self,column,pattern,insensitive=insensitive)
    def where_starts_with(self,name,value):
        from .orm_tools import column
        if not isinstance(value,str):raise TypeError("Expected string prefix")
        return self.filter(column(self.model,name).startswith(value,autoescape=True))

    def where_contains(self,name,value,*,insensitive=False):
        """Match a literal substring rather than interpreting SQL wildcards."""
        from .orm_tools import column
        if not isinstance(value,str) or type(insensitive) is not bool:
            raise ValueError("Invalid substring filter")
        attr=column(self.model,name)
        return self.filter(attr.icontains(value,autoescape=True) if insensitive else attr.contains(value,autoescape=True))

    def where_not_contains(self,name,value,*,insensitive=False):
        """Exclude rows containing a literal substring, retaining SQL null semantics."""
        from .orm_tools import column
        if not isinstance(value,str) or type(insensitive) is not bool:
            raise ValueError("Invalid substring filter")
        attr=column(self.model,name)
        predicate=attr.icontains(value,autoescape=True) if insensitive else attr.contains(value,autoescape=True)
        return self.filter(~predicate)

    def where_ends_with(self,name,value):
        from .orm_tools import column
        if not isinstance(value,str):raise TypeError("Expected string suffix")
        return self.filter(column(self.model,name).endswith(value,autoescape=True))

    def where_not_starts_with(self,name,value):
        from .orm_tools import column
        if not isinstance(value,str):raise TypeError("Expected string prefix")
        return self.filter(~column(self.model,name).startswith(value,autoescape=True))

    def where_not_ends_with(self,name,value):
        from .orm_tools import column
        if not isinstance(value,str):raise TypeError("Expected string suffix")
        return self.filter(~column(self.model,name).endswith(value,autoescape=True))

    def where_not_equal(self,name,value):
        from .orm_tools import column
        attr=column(self.model,name)
        return self.filter(attr.is_not(None) if value is None else attr!=value)

    def pluck_rows(self,names):
        from .orm_tools import column
        if not isinstance(names,(tuple,list)) or not 1<=len(names)<=32 or any(not isinstance(name,str) for name in names) or len(set(names))!=len(names):raise ValueError("Invalid projection")
        attrs=[column(self.model,name).label(name) for name in names]
        stmt=self._select().with_only_columns(*attrs,maintain_column_froms=True)
        result=self.session.execute(stmt).mappings()
        try:return [dict(row) for row in result]
        finally:result.close()

    def order_by_nulls(self,name,*,descending=False,nulls_first=False):
        from .orm_tools import column
        from sqlalchemy import case
        if type(descending) is not bool or type(nulls_first) is not bool:raise ValueError("Invalid ordering policy")
        attr=column(self.model,name)
        rank=case((attr.is_(None),0 if nulls_first else 1),else_=1 if nulls_first else 0)
        return self._new(self.statement.order_by(rank.asc(),attr.desc() if descending else attr.asc()))

    def _selected_columns(self,names):
        from .orm_tools import column
        if not isinstance(names,(list,tuple)) or not 1<=len(names)<=32 or any(not isinstance(name,str) for name in names) or len(set(names))!=len(names):raise ValueError("Invalid column selection")
        return tuple(column(self.model,name) for name in names)

    def where_null_all(self,names):
        return self.filter(*(attr.is_(None) for attr in self._selected_columns(names)))

    def where_null_any(self,names):
        from sqlalchemy import or_
        return self.filter(or_(*(attr.is_(None) for attr in self._selected_columns(names))))

    def where_not_null_all(self,names):
        return self.filter(*(attr.is_not(None) for attr in self._selected_columns(names)))

    def where_not_null_any(self, names):
        from sqlalchemy import or_
        return self.filter(or_(*(attr.is_not(None) for attr in self._selected_columns(names))))

    def where_true(self, name):
        from .orm_tools import column
        return self.filter(column(self.model,name).is_(True))

    def where_false(self, name):
        from .orm_tools import column
        return self.filter(column(self.model,name).is_(False))

    def where_empty_string(self, name):
        from .orm_tools import column
        return self.filter(column(self.model,name)=='')

    def where_not_empty_string(self, name):
        from .orm_tools import column
        return self.filter(column(self.model,name)!='')

    def where_lower_equal(self, name, value):
        from .orm_tools import column
        if not isinstance(value,str): raise TypeError('Expected string')
        return self.filter(func.lower(column(self.model,name))==func.lower(value))

    def where_length_between(self, name, minimum, maximum):
        from .orm_tools import column
        if any(type(v) is not int for v in (minimum,maximum)) or not 0<=minimum<=maximum:
            raise ValueError('Invalid length range')
        return self.filter(func.length(column(self.model,name)).between(minimum,maximum))

    def where_distinct_from(self, name, value):
        from .orm_tools import column
        return self.filter(column(self.model,name).is_distinct_from(value))

    def where_not_distinct_from(self, name, value):
        from .orm_tools import column
        return self.filter(column(self.model,name).is_not_distinct_from(value))

    def where_modulo(self, name, divisor, remainder=0):
        from .orm_tools import column
        if type(divisor) is not int or divisor<=0 or type(remainder) is not int or not 0<=remainder<divisor:
            raise ValueError('Invalid modulo condition')
        return self.filter(column(self.model,name)%divisor==remainder)

    def pluck_tuples(self,names):
        attrs=self._selected_columns(names)
        stmt=self._select().with_only_columns(*attrs,maintain_column_froms=True)
        result=self.session.execute(stmt)
        try:return [tuple(row) for row in result]
        finally:result.close()

    def distinct_rows(self,names):
        attrs=self._selected_columns(names)
        scoped=self._select().with_only_columns(*(attr.label(name) for attr,name in zip(attrs,names)),maintain_column_froms=True).subquery()
        result=self.session.execute(select(*scoped.c).distinct()).mappings()
        try:return [dict(row) for row in result]
        finally:result.close()

    def offset(self,amount):
        from .query_extensions import offset
        return offset(self,amount)
    def reorder(self,column,*,descending=False):
        from .query_extensions import reorder
        return reorder(self,column,descending=descending)
    def reorder_many(self,ordering):
        from .query_extensions import reorder_many
        return reorder_many(self,ordering)

    def first_or_fail(self):
        from .query_extensions import first_or_fail
        return first_or_fail(self)
    def sole(self):
        from .query_extensions import sole
        return sole(self)
    def value(self,column):
        from .query_extensions import value
        return value(self,column)
    def value_or_fail(self,name):
        """Return a mapped value from the first matching row or raise if absent."""
        from .orm_tools import column
        attr=column(self.model,name)
        row=self.first_or_fail()
        return getattr(row,attr.key)

    def sole_value(self,name):
        """Return one column value only if the scoped query has exactly one row."""
        from .orm_tools import column
        attr=column(self.model,name)
        row=self.sole()
        return getattr(row,attr.key)

    def distinct_values(self,column):
        from .query_extensions import distinct_values
        return distinct_values(self,column)
    def aggregate(self,column,operation):
        from .query_extensions import aggregate
        return aggregate(self,column,operation)
    def count_distinct_rows(self,names):
        from .query_extensions import count_distinct_rows
        return count_distinct_rows(self,names)

    def aggregate_or(self,column,operation,default):
        from .query_extensions import aggregate_or
        return aggregate_or(self,column,operation,default)

    def sum(self,column):
        return self.aggregate(column,'sum')

    def average(self,column):
        return self.aggregate(column,'avg')

    def minimum(self,column):
        return self.aggregate(column,'min')

    def maximum(self,column):
        return self.aggregate(column,'max')

    def count_non_null(self,column):
        return self.aggregate(column,'count')

    def count_distinct(self,column):
        return self.aggregate(column,'count_distinct')

    def count_null(self,column):
        from .orm_tools import column as mapped_column
        attr=mapped_column(self.model,column)
        rows=self._select().with_only_columns(attr.label('metric'),maintain_column_froms=True).subquery()
        return self.session.scalar(select(func.count()).select_from(rows).where(rows.c.metric.is_(None)))


    def null_profile(self, names):
        """Return row, null and non-null counts for selected visible columns."""
        attrs = self._selected_columns(names)
        hidden = set(getattr(self.model, "__hidden__", ())) | {"password_hash", "digest", "secret"}
        if hidden.intersection(names):
            raise ValueError("Hidden projection field")
        stmt = self._select().with_only_columns(
            *(attr.label(f"field_{i}") for i, attr in enumerate(attrs)), maintain_column_froms=True)
        if all(getattr(stmt, field, None) is None for field in ("_limit_clause", "_offset_clause", "_fetch_clause")):
            stmt = stmt.order_by(None)
        source = stmt.subquery()
        result = self.session.execute(select(func.count(), *(func.count(col) for col in source.c))
                                      .select_from(source))
        try:row=result.one()
        finally:result.close()
        return {name: {"rows": row[0], "null": row[0] - count, "non_null": count}
                for name, count in zip(names, row[1:], strict=True)}

    def group_count(self,column):
        from .orm_tools import column as mapped_column
        attr=mapped_column(self.model,column)
        rows=self._select().with_only_columns(attr.label('group_key'),maintain_column_froms=True).subquery()
        stmt=select(rows.c.group_key,func.count()).group_by(rows.c.group_key)
        result=self.session.execute(stmt)
        try:return dict(result.all())
        finally:result.close()

    def group_aggregate(self,group_column,value_column,operation):
        from .orm_tools import column as mapped_column
        if operation not in ('sum','avg','min','max','count'): raise ValueError('Invalid aggregate')
        group=mapped_column(self.model,group_column)
        value=mapped_column(self.model,value_column)
        rows=self._select().with_only_columns(group.label('group_key'),value.label('metric'),maintain_column_froms=True).subquery()
        stmt=select(rows.c.group_key,getattr(func,operation)(rows.c.metric)).group_by(rows.c.group_key)
        result=self.session.execute(stmt)
        try:return dict(result.all())
        finally:result.close()

    def aggregate_many(self,metrics):
        from .orm_tools import column as mapped_column
        if not isinstance(metrics,dict) or not 1<=len(metrics)<=32: raise ValueError('Invalid metric selection')
        columns=[];operations=[]
        for index,(name,spec) in enumerate(metrics.items()):
            if not isinstance(name,str) or not name or not isinstance(spec,(tuple,list)) or len(spec)!=2 or spec[1] not in ('sum','avg','min','max','count','count_distinct'): raise ValueError('Invalid metric')
            columns.append(mapped_column(self.model,spec[0]).label('metric_'+str(index)))
            operations.append(spec[1])
        source=self._select().with_only_columns(*columns,maintain_column_froms=True)
        if all(getattr(source,key) is None for key in ("_limit_clause","_offset_clause","_fetch_clause")):
            source=source.order_by(None)
        rows=source.subquery()
        expressions=[]
        for col,op in zip(rows.c,operations): expressions.append(func.count(col.distinct()) if op=='count_distinct' else getattr(func,op)(col))
        result=self.session.execute(select(*expressions))
        try:return dict(zip(metrics,result.one(),strict=True))
        finally:result.close()

    def bulk_update(self,values,*,allowed):
        from .query_extensions import bulk_update
        return bulk_update(self,values,allowed=allowed)
    def increment(self,name,amount=1,*,allowed):
        """Adjust a numeric mapped column atomically; bulk hooks are bypassed."""
        from decimal import Decimal
        from math import isfinite
        from sqlalchemy import Integer,Numeric,Float,update
        from .orm_tools import column
        from .model_lifecycle import _allowed_fields
        from .query_extensions import _mutation_predicate
        if not self.session.in_transaction():raise RuntimeError("Active transaction required")
        if type(amount) not in (int,float,Decimal):raise ValueError("Invalid adjustment")
        try:
            finite=amount.is_finite() if isinstance(amount,Decimal) else isfinite(amount)
        except (OverflowError,ValueError):
            finite=False
        if not finite:raise ValueError("Invalid adjustment")
        attr=column(self.model,name)
        if name not in _allowed_fields(allowed) or name in set(self.model.primary_key_names())|{"deleted_at"}:
            raise ValueError("Protected adjustment field")
        if not isinstance(attr.property.columns[0].type,(Integer,Numeric,Float)):
            raise ValueError("Expected numeric column")
        condition=_mutation_predicate(self)
        result=self.session.execute(update(self.model).where(condition,attr.is_not(None)).values({name:attr+amount}).execution_options(synchronize_session=False))
        try:affected=result.rowcount
        finally:result.close()
        self.session.expire_all()
        return affected

    def decrement(self,name,amount=1,*,allowed):
        from decimal import Decimal
        if type(amount) not in (int,float,Decimal):raise ValueError("Invalid adjustment")
        if isinstance(amount,Decimal):
            if not amount.is_finite():raise ValueError("Invalid adjustment")
            amount=amount.copy_negate()
        else:amount=-amount
        return self.increment(name,amount,allowed=allowed)

    def bulk_restore(self):
        """Restore at most 500 scoped soft-deleted rows without model hooks."""
        from sqlalchemy import update
        from .query_extensions import _mutation_predicate
        if not issubclass(self.model,SoftDeletes):
            raise ValueError("Soft-deletable model required")
        if not self.session.in_transaction():
            raise RuntimeError("Active transaction required")
        condition=_mutation_predicate(self.only_trashed())
        result=self.session.execute(update(self.model).where(condition,self.model.deleted_at.is_not(None)).values(deleted_at=None))
        try:affected=result.rowcount
        finally:result.close()
        self.session.expire_all()
        return affected

    def bulk_delete(self,*,force=False):
        from .query_extensions import bulk_delete
        return bulk_delete(self,force=force)

    def when(self,condition,callback,otherwise=None):
        from .query_selection import when
        return when(self,condition,callback,otherwise)
    def unless(self,condition,callback,otherwise=None):
        from .query_selection import unless
        return unless(self,condition,callback,otherwise)
    def where_all(self,*expressions):
        from .query_selection import where_all
        return where_all(self,*expressions)
    def where_none(self,*expressions):
        from .query_selection import where_none
        return where_none(self,*expressions)
    def where_column(self,left,comparison,right):
        from .query_selection import where_column
        return where_column(self,left,comparison,right)
    def where_date(self,column,day):
        from .query_selection import where_date
        return where_date(self,column,day)
    def where_year(self,column,year):
        from .query_selection import where_year
        return where_year(self,column,year)
    def where_month(self,column,month):
        """Filter by calendar month using the database dialect's date extraction."""
        from sqlalchemy import extract,Date
        from .orm_tools import column as mapped_column
        attr=mapped_column(self.model,column)
        if not isinstance(attr.type,(Date,DateTime)):raise TypeError("Expected date or datetime column")
        if type(month) is not int or not 1<=month<=12:raise ValueError("Invalid calendar month")
        return self.filter(extract("month",attr)==month)
    def where_day(self,column,day):
        """Filter by day of month, retaining existing query predicates."""
        from sqlalchemy import extract,Date
        from .orm_tools import column as mapped_column
        attr=mapped_column(self.model,column)
        if not isinstance(attr.type,(Date,DateTime)):raise TypeError("Expected date or datetime column")
        if type(day) is not int or not 1<=day<=31:raise ValueError("Invalid calendar day")
        return self.filter(extract("day",attr)==day)
    def where_time(self,column,value):
        """Match a naive wall-clock time on a mapped datetime or time column."""
        from datetime import time
        from sqlalchemy import Time,cast
        from .orm_tools import column as mapped_column
        attr=mapped_column(self.model,column)
        if not isinstance(value,time) or value.tzinfo is not None:raise ValueError("Expected naive time")
        if isinstance(attr.type,Time):return self.filter(attr==value)
        if not isinstance(attr.type,DateTime):raise TypeError("Expected temporal column")
        # Extract components rather than casting: SQLite does not implement CAST AS TIME.
        from sqlalchemy import extract
        if value.microsecond:raise ValueError("Datetime time matching supports whole seconds")
        return self.filter(extract("hour",attr)==value.hour,extract("minute",attr)==value.minute,extract("second",attr)==value.second)
    def latest(self,column='created_at'):
        from .query_selection import latest
        return latest(self,column)
    def oldest(self,column='created_at'):
        from .query_selection import oldest
        return oldest(self,column)
    def doesnt_exist(self):
        from .query_selection import doesnt_exist
        return doesnt_exist(self)
    def find_many(self,identities):
        from .query_selection import find_many
        return find_many(self,identities)
    def simple_page(self,page=1,per_page=20):
        from .query_selection import simple_page
        return simple_page(self,page,per_page)

    def where_greater_than(self, name, value):
        from .orm_tools import column
        return self.filter(column(self.model, name) > value)

    def where_greater_or_equal(self, name, value):
        from .orm_tools import column
        return self.filter(column(self.model, name) >= value)

    def where_less_than(self, name, value):
        from .orm_tools import column
        return self.filter(column(self.model, name) < value)

    def where_less_or_equal(self, name, value):
        from .orm_tools import column
        return self.filter(column(self.model, name) <= value)

    def where_half_open(self, name, lower, upper):
        from .orm_tools import column
        if lower > upper:
            raise ValueError("Reversed bounds")
        attr = column(self.model, name)
        return self.filter(attr >= lower, attr < upper)

    def where_trimmed_equal(self, name, value):
        from .orm_tools import column
        if not isinstance(value, str):
            raise TypeError("Expected string")
        return self.filter(func.trim(column(self.model, name)) == value)

    def where_length_equal(self, name, length):
        from .orm_tools import column
        if type(length) is not int or length < 0:
            raise ValueError("Invalid length")
        return self.filter(func.length(column(self.model, name)) == length)

    def bounded_get(self, maximum):
        if type(maximum) is not int or not 1 <= maximum <= 10000:
            raise ValueError("Invalid row budget")
        from itertools import islice
        rows = self.session.scalars(self._select()).unique()
        try:
            result = list(islice(rows, maximum + 1))
        finally:
            rows.close()
        if len(result) > maximum:
            raise ValueError("Row budget exceeded")
        return result

    def first_n(self, count):
        if type(count) is not int or not 0 <= count <= 10000:
            raise ValueError("Invalid row count")
        if count==0:return []
        from itertools import islice
        rows = self.session.scalars(self._select()).unique()
        try:
            return list(islice(rows, count))
        finally:
            rows.close()

    def column_span(self, name):
        result = self.aggregate_many({"minimum": (name, "min"), "maximum": (name, "max")})
        return result["minimum"], result["maximum"]


class Database:
    def __init__(self,url):
        from sqlalchemy.engine import make_url
        url=make_url(url)
        is_sqlite=url.get_backend_name()=='sqlite'
        options={'connect_args':{'check_same_thread':False}} if is_sqlite else {}
        # PyWeb owns SQLite BEGIN statements through the SQLAlchemy begin event.
        # Python 3.12+ exposes an explicit DBAPI transaction-control mode.
        # Keep legacy control with isolation_level=None, even if its default changes.
        if is_sqlite and hasattr(sqlite3, 'LEGACY_TRANSACTION_CONTROL'):
            options['connect_args']['autocommit']=sqlite3.LEGACY_TRANSACTION_CONTROL
        if is_sqlite and url.database in (None, '', ':memory:'): options['poolclass']=StaticPool
        self.engine=create_engine(url,pool_pre_ping=True,**options)
        if self.engine.dialect.name=='sqlite':
            @event.listens_for(self.engine,'connect')
            def foreign_keys(conn,_):
                conn.isolation_level=None
                conn.execute('PRAGMA foreign_keys=ON')
            @event.listens_for(self.engine,'begin')
            def sqlite_begin(connection):
                mode=connection.get_execution_options().get('pyweb_sqlite_begin_mode','DEFERRED')
                if mode not in ('DEFERRED','IMMEDIATE','EXCLUSIVE'):
                    raise ValueError('Invalid SQLite transaction mode')
                connection.exec_driver_sql(
                    'BEGIN' if mode=='DEFERRED' else 'BEGIN '+mode,
                    execution_options={'_pyweb_internal_sqlite_begin': True},
                )
        self.Session=sessionmaker(bind=self.engine,expire_on_commit=False)
    @contextmanager
    def transaction(self):
        with self.Session.begin() as session: yield session
    def dependency(self):
        with self.transaction() as session: yield session

    def scalar(self,statement,parameters=None):
        with self.transaction() as session:
            result=session.execute(statement,parameters or {})
            try:return result.scalar_one()
            finally:result.close()

    def scalar_or_none(self,statement,parameters=None):
        with self.transaction() as session:
            result=session.execute(statement,parameters or {})
            try:return result.scalar_one_or_none()
            finally:result.close()

    def rows(self,statement,parameters=None):
        with self.transaction() as session:
            result=session.execute(statement,parameters or {}).mappings()
            try:return [dict(row) for row in result]
            finally:result.close()

    def first_row(self,statement,parameters=None):
        with self.transaction() as session:
            result=session.execute(statement,parameters or {}).mappings()
            try:
                row=result.first()
                return None if row is None else dict(row)
            finally:result.close()

    def execute(self,statement,parameters=None):
        with self.transaction() as session:
            result=session.execute(statement,parameters or {})
            try:return result.rowcount
            finally:result.close()

    def execute_many(self,statement,parameters):
        if not isinstance(parameters,(list,tuple)) or not 1<=len(parameters)<=10000 or any(not isinstance(p,dict) for p in parameters): raise ValueError('Invalid parameter batch')
        keys=set(parameters[0])
        if any(not isinstance(key,str) or not key for key in keys) or any(set(row)!=keys for row in parameters):
            raise ValueError("Inconsistent parameter batch")
        prepared=[dict(row) for row in parameters]
        with self.transaction() as session:
            result=session.execute(statement,prepared)
            try:return result.rowcount
            finally:result.close()

    def run(self,callback):
        if not callable(callback): raise TypeError('Expected transaction callback')
        return self.run_sequence((callback,))[0]

    def dialect_name(self):
        return self.engine.dialect.name

    def ping(self):
        from sqlalchemy import text
        return self.scalar(text('SELECT 1'))==1

    def dispose(self):
        self.engine.dispose()

    def scalars(self, statement, parameters=None, *, maximum=1000):
        from itertools import islice
        if type(maximum) is not int or not 1<=maximum<=10000:
            raise ValueError("Invalid result budget")
        with self.transaction() as session:
            result=session.execute(statement,parameters or {}).scalars()
            try:
                rows=list(islice(result,maximum+1))
            finally:
                result.close()
            if len(rows)>maximum:
                raise ValueError("Result budget exceeded")
            return rows

    def bounded_rows(self, statement, parameters=None, *, maximum=1000):
        from itertools import islice
        if type(maximum) is not int or not 1<=maximum<=10000:
            raise ValueError("Invalid result budget")
        with self.transaction() as session:
            result=session.execute(statement,parameters or {}).mappings()
            try:
                rows=[dict(row) for row in islice(result,maximum+1)]
            finally:
                result.close()
            if len(rows)>maximum:
                raise ValueError("Result budget exceeded")
            return rows

    def sole_row(self, statement, parameters=None):
        with self.transaction() as session:
            result=session.execute(statement,parameters or {}).mappings()
            try:return dict(result.one())
            finally:result.close()

    def sole_row_or_none(self, statement, parameters=None):
        with self.transaction() as session:
            result=session.execute(statement,parameters or {}).mappings()
            try:
                row=result.one_or_none()
                return None if row is None else dict(row)
            finally:result.close()

    def has_rows(self, statement, parameters=None):
        with self.transaction() as session:
            result=session.execute(statement,parameters or {})
            try:
                return result.first() is not None
            finally:
                result.close()

    def execute_transaction(self, operations):
        from collections.abc import Mapping
        from sqlalchemy.sql import Executable
        if not isinstance(operations,(list,tuple)) or not 1<=len(operations)<=100 or any(not isinstance(item,(tuple,list)) or len(item)!=2 or not isinstance(item[0],Executable) or not isinstance(item[1],Mapping) for item in operations):
            raise ValueError("Invalid transaction operations")
        prepared=tuple((stmt,dict(params)) for stmt,params in operations)
        with self.transaction() as session:
            counts=[]
            for stmt,params in prepared:
                result=session.execute(stmt,params)
                try:counts.append(result.rowcount)
                finally:result.close()
            return tuple(counts)

    def execute_named_transaction(self,operations,*,expected_counts=None):
        """Execute named statement/parameter pairs in one transaction."""
        from collections.abc import Mapping
        if not isinstance(operations,Mapping) or not 1<=len(operations)<=100:
            raise ValueError("Invalid named transaction operations")
        from sqlalchemy.sql import Executable
        if expected_counts is None:expected_counts={}
        if not isinstance(expected_counts,Mapping) or any(name not in operations or type(count) is not int or count<0 for name,count in expected_counts.items()):
            raise ValueError("Invalid expected row counts")
        expected_counts=dict(expected_counts)
        entries=tuple(operations.items())
        prepared=[]
        for name,item in entries:
            if not isinstance(name,str) or not name.strip() or len(name)>128 or any(ord(ch)<32 or ord(ch)==127 for ch in name):
                raise ValueError("Invalid operation name")
            if not isinstance(item,(tuple,list)) or len(item)!=2 or not isinstance(item[0],Executable) or not isinstance(item[1],Mapping):
                raise ValueError("Invalid transaction operation")
            prepared.append((item[0],dict(item[1])))
        names=tuple(name for name,_ in entries)
        if len(set(names))!=len(names):raise ValueError("Duplicate operation name")
        with self.transaction() as session:
            counts={}
            for name,(statement,params) in zip(names,prepared,strict=True):
                result=session.execute(statement,params)
                try:count=result.rowcount
                finally:result.close()
                if name in expected_counts and count!=expected_counts[name]:raise ValueError("Unexpected row count")
                counts[name]=count
            return counts

    def run_named_sequence(self,callbacks):
        """Execute named callbacks in one transaction and return ordered results."""
        from collections.abc import Mapping
        if not isinstance(callbacks,Mapping) or not 1<=len(callbacks)<=100:
            raise ValueError("Invalid named callback selection")
        entries=tuple(callbacks.items())
        if any(not isinstance(name,str) or not name.strip() or len(name)>128 or
               any(ord(ch)<32 or ord(ch)==127 for ch in name) or not callable(callback)
               for name,callback in entries):
            raise ValueError("Invalid named callback")
        names=tuple(name for name,_ in entries)
        if len(set(names))!=len(names):raise ValueError("Duplicate callback name")
        return dict(zip(names,self.run_sequence(tuple(callback for _,callback in entries)),strict=True))

    def run_sequence(self, callbacks):
        from .orm_tools import sync_call
        if not isinstance(callbacks,(list,tuple)) or not 1<=len(callbacks)<=100 or any(not callable(fn) for fn in callbacks):
            raise ValueError("Invalid transaction callbacks")
        callbacks=tuple(callbacks)
        from inspect import iscoroutinefunction,isgeneratorfunction,isasyncgenfunction
        for callback in callbacks:
            for candidate in (callback,getattr(callback,"__call__",None)):
                if any(check(candidate) for check in (iscoroutinefunction,isgeneratorfunction,isasyncgenfunction)):
                    raise TypeError("Expected synchronous completed callback")
        with self.transaction() as session:
            transaction=session.get_transaction()
            def prevent_commit(current_session):
                if not current_session.in_nested_transaction():
                    raise RuntimeError("Callback must not commit sequence transaction")
            event.listen(session,"before_commit",prevent_commit)
            try:
                results=[]
                for callback in callbacks:
                    results.append(sync_call(callback,session))
                    if transaction is None or not transaction.is_active or session.get_transaction() is not transaction:
                        raise RuntimeError("Callback ended its transaction")
                    if session.in_nested_transaction():
                        raise RuntimeError("Callback left a nested transaction open")
                    session.flush()
                return tuple(results)
            finally:
                event.remove(session,"before_commit",prevent_commit)

    def rollback_named_preview(self,callbacks):
        """Run named steps against one rollback-only transaction."""
        from collections.abc import Mapping
        from inspect import iscoroutinefunction,isgeneratorfunction,isasyncgenfunction
        from .orm_tools import sync_call
        if not isinstance(callbacks,Mapping) or not 1<=len(callbacks)<=100:
            raise ValueError("Invalid named callback selection")
        entries=tuple(callbacks.items())
        for name,callback in entries:
            if not isinstance(name,str) or not name.strip() or len(name)>128 or any(ord(ch)<32 or ord(ch)==127 for ch in name) or not callable(callback):
                raise ValueError("Invalid named callback")
            for candidate in (callback,getattr(callback,"__call__",None)):
                if any(check(candidate) for check in (iscoroutinefunction,isgeneratorfunction,isasyncgenfunction)):
                    raise TypeError("Expected synchronous completed callback")
        if len({name for name,_ in entries})!=len(entries):raise ValueError("Duplicate callback name")
        def preview(session):
            transaction=session.get_transaction()
            results={}
            for name,callback in entries:
                results[name]=sync_call(callback,session)
                if not transaction.is_active or session.get_transaction() is not transaction or session.in_nested_transaction():
                    raise RuntimeError("Callback ended or changed its transaction")
                session.flush()
            return results
        return self.rollback_preview(preview)

    def rollback_preview(self, callback):
        from .orm_tools import sync_call
        if not callable(callback):
            raise TypeError("Expected callback")
        with self.Session() as session:
            transaction=session.begin()
            def prevent_commit(current_session):
                if not current_session.in_nested_transaction():
                    raise RuntimeError("Callback must not commit preview transaction")
            event.listen(session,"before_commit",prevent_commit)
            try:
                result=sync_call(callback,session)
                if not transaction.is_active or session.get_transaction() is not transaction:
                    raise RuntimeError("Callback must not end the transaction")
                if session.in_nested_transaction():
                    raise RuntimeError("Callback left a nested transaction open")
                session.flush()
                return result
            finally:
                event.remove(session,"before_commit",prevent_commit)
                if transaction.is_active:
                    transaction.rollback()

    def execute_expect(self, statement, parameters=None, *, expected=1):
        if type(expected) is not int or expected<0:
            raise ValueError("Invalid expected row count")
        with self.transaction() as session:
            result=session.execute(statement,parameters or {})
            try:count=result.rowcount
            finally:result.close()
            if count!=expected:
                raise ValueError("Unexpected affected row count")
            return count

    def scalar_map(self, statements):
        from collections.abc import Mapping
        from sqlalchemy.sql import Executable
        if not isinstance(statements,Mapping) or not 1<=len(statements)<=100 or any(not isinstance(k,str) or not k or not isinstance(v,(list,tuple)) or len(v)!=2 or not isinstance(v[1],Mapping) for k,v in statements.items()):
            raise ValueError("Invalid statement mapping")
        entries=tuple(statements.items())
        if any(not isinstance(stmt,Executable) or not key.strip() or len(key)>128 or any(ord(ch)<32 or ord(ch)==127 for ch in key) for key,(stmt,_) in entries):
            raise ValueError('Invalid statement mapping')
        if len({key for key,_ in entries})!=len(entries):raise ValueError('Duplicate statement name')
        prepared=tuple((key,stmt,dict(params)) for key,(stmt,params) in entries)
        with self.transaction() as session:
            values={}
            for key,stmt,params in prepared:
                result=session.execute(stmt,params)
                try:values[key]=result.scalar_one()
                finally:result.close()
            return values
