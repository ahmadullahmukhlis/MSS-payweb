from sqlalchemy import select,func,inspect
from .database import Model,SoftDeletes
from .orm_tools import global_predicates,column,predicate

class AsyncQuery:
    def __init__(self,model,session,statement=None,*,include_deleted=False):
        if not isinstance(model,type) or not issubclass(model,Model):raise TypeError("Expected model")
        if type(include_deleted) is not bool:raise ValueError('Invalid deletion scope')
        self.include_deleted=include_deleted
        self.model=model
        self.session=session
        self.statement=select(model) if statement is None else statement
    def _new(self,stmt):
        return AsyncQuery(self.model,self.session,stmt,include_deleted=self.include_deleted)

    def with_trashed(self):
        if not issubclass(self.model,SoftDeletes):raise ValueError('Soft-deletable model required')
        return AsyncQuery(self.model,self.session,self.statement,include_deleted=True)

    def only_trashed(self):
        return self.with_trashed().where(self.model.deleted_at.is_not(None))

    async def count_trashed(self):
        """Count deleted rows under the original query predicates."""
        return await self.only_trashed().count()

    async def get_trashed(self,*,maximum=1000):
        return await self.only_trashed().all(maximum=maximum)

    async def find_trashed(self,identity):
        return await self.only_trashed().find(identity)

    async def trashed_exists(self):
        return await self.only_trashed().exists()

    def _scoped(self):
        stmt=self.statement.where(*global_predicates(self.model,self.session.sync_session))
        if issubclass(self.model,SoftDeletes) and not self.include_deleted:stmt=stmt.where(self.model.deleted_at.is_(None))
        return stmt
    def where(self,*conditions):
        return self._new(self.statement.where(*(predicate(c) for c in conditions)))
    def where_equal(self,**values):
        return self.where(*(column(self.model,k)==v for k,v in values.items()))
    def where_key(self,identity):
        keys=inspect(self.model).primary_key
        values=tuple(identity) if isinstance(identity,(tuple,list)) else (identity,)
        if len(keys)!=len(values) or any(v is None for v in values):raise ValueError("Invalid identity")
        return self.where(*(k==v for k,v in zip(keys,values,strict=True)))
    def where_keys(self,identities,*,exclude=False):
        from sqlalchemy import tuple_,false
        if type(exclude) is not bool or not isinstance(identities,(list,tuple)):
            raise ValueError("Invalid identity selection")
        keys=tuple(inspect(self.model).primary_key)
        if not keys or len(identities)*len(keys)>500:raise ValueError("Identity budget exceeded")
        rows=[]
        for identity in identities:
            values=tuple(identity) if isinstance(identity,(tuple,list)) else (identity,)
            if len(values)!=len(keys) or any(v is None for v in values):raise ValueError("Invalid identity")
            rows.append(values)
        if not rows:return self if exclude else self.where(false())
        condition=keys[0].in_([row[0] for row in rows]) if len(keys)==1 else tuple_(*keys).in_(rows)
        return self.where(~condition if exclude else condition)

    def where_keys_not(self,identities):
        return self.where_keys(identities,exclude=True)

    async def find_many(self,identities):
        return await self.where_keys(identities).all(maximum=500)

    def order(self,name,*,descending=False):
        if type(descending) is not bool:raise TypeError("Expected boolean")
        key=column(self.model,name)
        return self._new(self.statement.order_by(key.desc() if descending else key.asc()))
    @staticmethod
    def _cap(stmt,maximum):
        from .database_async_session import _bounded_select
        return _bounded_select(stmt,maximum)

    @staticmethod
    def _first_cap(stmt):
        bounded=AsyncQuery._cap(stmt,1)
        return bounded if bounded._limit_clause.value==0 else bounded.limit(1)

    async def all(self,*,maximum=1000):
        if type(maximum) is not int or not 1<=maximum<=10000:raise ValueError("Invalid row budget")
        statement=self._cap(self._scoped(),maximum)
        if statement._limit_clause.value==0:return []
        result=await self.session.scalars(statement)
        try:
            rows=result.unique().all()
            if len(rows)>maximum:raise ValueError("Row budget exceeded")
            return rows
        finally:result.close()
    def select_only(self,*names):
        """Load only explicitly visible model fields; forbid deferred lazy SQL."""
        from sqlalchemy.orm import load_only
        if not 1<=len(names)<=64 or any(not isinstance(name,str) for name in names) or len(set(names))!=len(names):
            raise ValueError("Invalid projection")
        return self._new(self.statement.options(load_only(*(self._visible_column(name) for name in names),raiseload=True)))

    def without_lazy_relationships(self):
        """Reject implicit relationship loads unless explicitly eager loaded."""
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
        if self.session.sync_session.get_bind(mapper=self.model).dialect.name != "postgresql":
            raise NotImplementedError("Row locking currently supported on PostgreSQL only")
        return self._new(self.statement.with_for_update(read=read,nowait=nowait,skip_locked=skip_locked))

    def populate_existing(self):
        """Refresh selected identity-map instances from the query result."""
        return self._new(self.statement.execution_options(populate_existing=True))

    def without_autoflush(self):
        """Execute this query without automatically flushing pending changes."""
        return self._new(self.statement.execution_options(autoflush=False))

    async def resource_rows(self,*,fields,relations=None,maximum=1000):
        """Serialize bounded query results without implicit asynchronous lazy loads."""
        from .model_serialization import resource_selection,resource_collection
        fields,relations=resource_selection(self.model,fields,relations)
        rows=await self.all(maximum=maximum)
        return resource_collection(rows,model=self.model,fields=fields,relations=relations)

    async def first(self):
        stmt=self._first_cap(self._scoped())
        if stmt._limit_clause.value==0:return None
        result=await self.session.scalars(stmt)
        try:return result.first()
        finally:result.close()
    async def find(self,identity):
        return await self.where_key(identity).first()
    async def count(self):
        return await self.session.scalar(select(func.count()).select_from(self._aggregate_source(self._scoped()).subquery()))
    async def count_models(self):
        """Count distinct mapped identities within the current query window."""
        keys=tuple(inspect(self.model).primary_key)
        source=self._aggregate_source(self._scoped()).subquery()
        projected=[source.corresponding_column(key) for key in keys]
        if any(key is None for key in projected):raise ValueError("Model identity not projected")
        identities=select(*projected).distinct().subquery()
        return await self.session.scalar(select(func.count()).select_from(identities))

    async def page_models(self,number=1,size=20,*,descending=False):
        """Page distinct model identities in primary-key order."""
        result,_=await self._page_model_selection(number,size,descending=descending)
        return result

    async def _page_model_selection(self,number,size,*,descending=False):
        if type(number) is not int or not 1<=number<=100000 or type(size) is not int or not 1<=size<=100:
            raise ValueError("Invalid page")
        self._require_unwindowed()
        if type(descending) is not bool:raise ValueError("Invalid page direction")
        keys=tuple(inspect(self.model).primary_key)
        ordering=tuple(key.desc() for key in keys) if descending else keys
        if size*len(keys)>500:raise ValueError("Identity parameter budget exceeded")
        scoped=self._scoped()
        stmt=scoped.order_by(None).with_only_columns(*keys,maintain_column_froms=True).distinct().order_by(*ordering)
        result=await self.session.execute(stmt.offset((number-1)*size).limit(size+1))
        try:identities=[tuple(row) for row in result.all()]
        finally:result.close()
        selected=identities[:size]
        if not selected:return {"items":[],"page":number,"has_more":False},None
        from sqlalchemy import and_,or_
        condition=or_(*(and_(*(key==value for key,value in zip(keys,row,strict=True))) for row in selected))
        result=await self.session.scalars(scoped.where(condition).order_by(None).order_by(*ordering))
        try:items=result.unique().all()
        finally:result.close()
        return {"items":items,"page":number,"has_more":len(identities)>size},selected[-1]

    async def cursor_page_models(self,*,after=None,before=None,size=20,descending=False):
        """Read a distinct model page after a complete primary-key identity."""
        query=self
        keys=tuple(inspect(self.model).primary_key)
        if after is not None:
            values=tuple(after) if isinstance(after,(tuple,list)) else (after,)
            if len(values)!=len(keys) or any(value is None for value in values):
                raise ValueError("Invalid identity cursor")
            from sqlalchemy import and_,or_
            query=self.where(or_(*(and_(*(keys[j]==values[j] for j in range(i)),key>values[i])
                                   for i,key in enumerate(keys))))
        if before is not None:
            values=tuple(before) if isinstance(before,(tuple,list)) else (before,)
            if len(values)!=len(keys) or any(value is None for value in values):
                raise ValueError("Invalid identity cursor")
            from sqlalchemy import and_,or_
            query=query.where(or_(*(and_(*(keys[j]==values[j] for j in range(i)),key<values[i])
                                    for i,key in enumerate(keys))))
        result,boundary=await query._page_model_selection(1,size,descending=descending)
        rows=result["items"]
        cursor=boundary if result["has_more"] else None
        return {"items":rows,"size":size,"has_more":result["has_more"],"next_cursor":cursor}

    async def page(self,number=1,size=20):
        if type(number) is not int or not 1<=number<=100000 or type(size) is not int or not 1<=size<=100:raise ValueError("Invalid page")
        self._require_unwindowed()
        stmt=self._scoped().order_by(*inspect(self.model).primary_key).offset((number-1)*size).limit(size+1)
        result=await self.session.scalars(stmt)
        try:
            rows=result.unique().all()
            return {"items":rows[:size],"page":number,"has_more":len(rows)>size}
        finally:result.close()

    @staticmethod
    def _membership_values(values):
        from sqlalchemy.sql import Select
        from sqlalchemy.sql.selectable import ScalarSelect
        if isinstance(values,(Select,ScalarSelect)):
            statement=values.element if isinstance(values,ScalarSelect) else values
            if len(statement.selected_columns)!=1:raise ValueError("Expected one membership column")
        elif not isinstance(values,(tuple,list)) or len(values)>1000 or any(v is None for v in values):
            raise ValueError("Invalid membership values")
        return values

    def where_in(self,name,values):
        values=self._membership_values(values)
        return self.where(column(self.model,name).in_(values))

    def where_not_in(self,name,values):
        values=self._membership_values(values)
        return self.where(column(self.model,name).not_in(values))

    def where_null(self,name):
        return self.where(column(self.model,name).is_(None))

    def where_not_null(self,name):
        return self.where(column(self.model,name).is_not(None))

    def where_has(self,name,*criteria,include_deleted=False):
        from .relationships import related_predicate
        return self.where(related_predicate(self.model,name,criteria,include_deleted=include_deleted))

    def where_doesnt_have(self,name,*criteria,include_deleted=False):
        from .relationships import related_predicate
        return self.where(~related_predicate(self.model,name,criteria,include_deleted=include_deleted))

    def with_scoped_related(self,name,*criteria,include_deleted=False):
        from .relationships import related_loader
        return self._new(self.statement.options(related_loader(self.model,name,criteria,include_deleted=include_deleted)))

    def with_where_has(self,name,*criteria,include_deleted=False):
        """Filter parents and eager load only matching scoped relationships."""
        from .relationships import related_filter_loader
        condition,loader=related_filter_loader(
            self.model,name,criteria,session=self.session.sync_session,
            include_deleted=include_deleted)
        return self._new(self.statement.where(condition).options(loader).execution_options(populate_existing=True))

    def with_related(self,*names):
        from .relationships import related_loader
        if not 1<=len(names)<=16 or any(not isinstance(n,str) for n in names) or len(set(names))!=len(names):
            raise ValueError("Invalid relationship selection")
        return self._new(self.statement.options(*(related_loader(self.model,name) for name in names)))

    def with_related_trashed(self,*names):
        """Include deleted related rows without changing the parent deletion scope."""
        from .relationships import related_loader
        if not 1<=len(names)<=16 or any(not isinstance(n,str) for n in names) or len(set(names))!=len(names):
            raise ValueError("Invalid relationship selection")
        return self._new(self.statement.options(*(related_loader(self.model,name,include_deleted=True) for name in names)))

    def where_related_count(self,name,comparison,count,*,predicate=None,include_deleted=False):
        from .relation_stats import count_predicate
        return self.where(count_predicate(self.model,name,comparison,count,predicate=predicate,include_deleted=include_deleted))

    async def relation_stats(self,*,maximum=1000,**stats):
        import re
        from .relation_stats import RelationStat
        if not 1<=len(stats)<=16 or any(not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]{0,63}',k) or not isinstance(v,RelationStat) for k,v in stats.items()):
            raise ValueError("Invalid relation statistics")
        stmt=self._scoped().add_columns(*(v.expression(self.model).label(k) for k,v in stats.items()))
        result=await self.session.execute(self._cap(stmt,maximum))
        try:
            rows=result.unique().all()
            if len(rows)>maximum:raise ValueError("Row budget exceeded")
            return [(row[0],dict(zip(stats,row[1:],strict=True))) for row in rows]
        finally:result.close()

    def where_any_related(self,*names,include_deleted=False):
        from .relationships import related_predicate
        if not 1<=len(names)<=16:raise ValueError("Invalid relationship selection")
        return self.where_any(*(related_predicate(self.model,name,include_deleted=include_deleted) for name in names))

    def where_all_related(self,*names,include_deleted=False):
        from .relationships import related_predicate
        if not 1<=len(names)<=16:raise ValueError("Invalid relationship selection")
        return self.where(*(related_predicate(self.model,name,include_deleted=include_deleted) for name in names))

    def where_no_related(self,*names,include_deleted=False):
        from .relationships import related_predicate
        if not 1<=len(names)<=16:raise ValueError("Invalid relationship selection")
        return self.where_none(*(related_predicate(self.model,name,include_deleted=include_deleted) for name in names))

    async def related_exists(self,name,*criteria,include_deleted=False):
        return await self.where_has(name,*criteria,include_deleted=include_deleted).exists()

    def where_has_mapped(self,criteria,*,include_deleted=False,match_all=True):
        """Combine explicit predicates across mapped relationship paths."""
        from collections.abc import Mapping
        from sqlalchemy import and_,or_
        from .relationships import related_predicate
        if not isinstance(criteria,Mapping) or not 1<=len(criteria)<=16 or type(match_all) is not bool:
            raise ValueError("Invalid relationship criteria")
        if type(include_deleted) is not bool:
            raise ValueError("Invalid deletion scope")
        expressions=[]
        for name,conditions in criteria.items():
            if not isinstance(conditions,(tuple,list)) or len(conditions)>16:
                raise ValueError("Invalid relationship predicates")
            expressions.append(related_predicate(self.model,name,tuple(predicate(c) for c in conditions),include_deleted=include_deleted))
        return self.where((and_ if match_all else or_)(*expressions))

    def where_lacks_mapped(self,criteria,*,include_deleted=False):
        """Require absence of each independently constrained relationship."""
        from collections.abc import Mapping
        if not isinstance(criteria,Mapping) or not 1<=len(criteria)<=16:
            raise ValueError("Invalid relationship criteria")
        result=self
        for name,conditions in criteria.items():
            if not isinstance(conditions,(tuple,list)) or len(conditions)>16:
                raise ValueError("Invalid relationship predicates")
            result=result.where_doesnt_have(name,*(predicate(c) for c in conditions),include_deleted=include_deleted)
        return result

    def when(self,condition,callback,otherwise=None):
        from .orm_tools import sync_call
        fn=callback if condition else otherwise
        if fn is None:return self
        if not callable(fn):raise TypeError("Expected query callback")
        result=sync_call(fn,self)
        if not isinstance(result,AsyncQuery) or result.model is not self.model or result.session is not self.session:
            raise TypeError("Callback must preserve model and session")
        return result

    def unless(self,condition,callback,otherwise=None):
        return self.when(not condition,callback,otherwise)

    def scope(self,name,*args,**kwargs):
        import re
        if not isinstance(name,str) or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]{0,63}',name):
            raise ValueError("Invalid scope name")
        callback=getattr(self.model,"scope_"+name,None)
        if not callable(callback):raise ValueError("Unknown scope")
        return self.when(True,lambda q:callback(q,*args,**kwargs))

    def where_column(self,left,comparison,right):
        import operator
        operations={"=":operator.eq,"==":operator.eq,"!=":operator.ne,"<>":operator.ne,">":operator.gt,">=":operator.ge,"<":operator.lt,"<=":operator.le}
        if not isinstance(comparison,str) or comparison not in operations:raise ValueError("Invalid comparison")
        return self.where(operations[comparison](column(self.model,left),column(self.model,right)))

    async def bulk_update(self,values,*,allowed):
        from .database import Query
        if not self.session.in_transaction():raise RuntimeError("Active transaction required")
        return await self.session.run_sync(lambda session:Query(self.model,session,self.statement,include_deleted=self.include_deleted).bulk_update(values,allowed=allowed))

    async def increment(self,name,amount=1,*,allowed):
        """Apply an atomic numeric adjustment within the caller's transaction."""
        from .database import Query
        if not self.session.in_transaction():
            raise RuntimeError("Active transaction required")
        return await self.session.run_sync(lambda sync:Query(self.model,sync,self.statement,include_deleted=self.include_deleted).increment(name,amount,allowed=allowed))

    async def decrement(self,name,amount=1,*,allowed):
        from .database import Query
        if not self.session.in_transaction():raise RuntimeError("Active transaction required")
        return await self.session.run_sync(lambda sync:Query(self.model,sync,self.statement,include_deleted=self.include_deleted).decrement(name,amount,allowed=allowed))

    async def bulk_restore(self):
        """Restore scoped deleted records within the caller's transaction."""
        from sqlalchemy import update
        from .database import Query
        from .query_extensions import _mutation_predicate
        if not issubclass(self.model,SoftDeletes):
            raise ValueError("Soft-deletable model required")
        if not self.session.in_transaction():
            raise RuntimeError("Active transaction required")
        def restore(sync):
            query=Query(self.model,sync,self.statement,include_deleted=True).only_trashed()
            condition=_mutation_predicate(query)
            result=sync.execute(update(self.model).where(condition,self.model.deleted_at.is_not(None)).values(deleted_at=None))
            try:restored=result.rowcount
            finally:result.close()
            sync.expire_all()
            return restored
        return await self.session.run_sync(restore)

    async def bulk_delete(self,*,force=False):
        from .database import Query
        if not self.session.in_transaction():raise RuntimeError("Active transaction required")
        return await self.session.run_sync(lambda session:Query(self.model,session,self.statement,include_deleted=self.include_deleted).bulk_delete(force=force))

    async def count_distinct_rows(self,names):
        if not isinstance(names,(list,tuple)) or not 1<=len(names)<=16 or any(not isinstance(n,str) for n in names) or len(set(names))!=len(names):
            raise ValueError("Invalid projection")
        columns=[self._visible_column(n).label("field_"+str(i)) for i,n in enumerate(names)]
        source=self._aggregate_source(self._scoped().with_only_columns(*columns,maintain_column_froms=True)).subquery()
        distinct=select(*source.c).distinct().subquery()
        return await self.session.scalar(select(func.count()).select_from(distinct))

    async def group_aggregate(self,group_column,value_column,operation,*,maximum=1000):
        if operation not in ("sum","avg","min","max","count"):raise ValueError("Invalid aggregate")
        group=self._visible_column(group_column).label("group_key")
        value=self._visible_column(value_column).label("metric")
        source=self._aggregate_source(self._scoped().with_only_columns(group,value,maintain_column_froms=True)).subquery()
        stmt=select(source.c.group_key,getattr(func,operation)(source.c.metric)).group_by(source.c.group_key)
        result=await self.session.execute(self._cap(stmt,maximum))
        try:
            rows=result.all()
            if len(rows)>maximum:raise ValueError("Group budget exceeded")
            return dict(rows)
        finally:result.close()

    async def distinct_rows(self,names,*,maximum=1000):
        if not isinstance(names,(list,tuple)) or not 1<=len(names)<=16 or any(not isinstance(n,str) for n in names) or len(set(names))!=len(names):
            raise ValueError("Invalid projection")
        columns=[self._visible_column(n).label(n) for n in names]
        source=self._aggregate_source(self._scoped().with_only_columns(*columns,maintain_column_froms=True)).subquery()
        result=await self.session.execute(self._cap(select(*source.c).distinct(),maximum))
        try:
            rows=result.mappings().all()
            if len(rows)>maximum:raise ValueError("Row budget exceeded")
            return [dict(row) for row in rows]
        finally:result.close()

    async def paginate(self,page=1,per_page=20):
        self._require_unwindowed()
        if type(page) is not int or not 1<=page<=100000 or type(per_page) is not int or not 1<=per_page<=100:
            raise ValueError("Invalid pagination")
        total=await self.count()
        result=await self.page(page,per_page)
        return {"data":result["items"],"total":total,"page":page,"per_page":per_page,"last_page":max(1,(total+per_page-1)//per_page),"has_more":result["has_more"]}

    async def resource_cursor_page_models(self,*,after=None,before=None,per_page=20,fields,relations=None,descending=False):
        """Serialize a distinct cursor page without implicit lazy reads."""
        from .model_serialization import resource_selection,resource_collection
        fields,relations=resource_selection(self.model,fields,relations)
        result=await self.cursor_page_models(after=after,before=before,size=per_page,descending=descending)
        data=resource_collection(result["items"],model=self.model,fields=fields,relations=relations)
        return {"data":data,"per_page":per_page,"has_more":result["has_more"],"next_cursor":result["next_cursor"]}

    async def paginate_models(self,page=1,per_page=20,*,descending=False):
        """Return distinct mapped models with total and last-page metadata."""
        result=await self.page_models(page,per_page,descending=descending)
        total=await self.count_models()
        return {"data":result["items"],"total":total,"page":page,"per_page":per_page,
                "last_page":max(1,(total+per_page-1)//per_page),"has_more":result["has_more"]}

    async def resource_page_models(self,page=1,per_page=20,*,fields,relations=None,descending=False):
        """Serialize a distinct-identity page with model totals."""
        from .model_serialization import resource_selection,resource_collection
        fields,relations=resource_selection(self.model,fields,relations)
        result=await self.paginate_models(page,per_page,descending=descending)
        result["data"]=resource_collection(result["data"],model=self.model,fields=fields,relations=relations)
        return result

    async def resource_page(self,page=1,per_page=20,*,fields,relations=None):
        """Return a paginated resource envelope without implicit lazy reads."""
        from .model_serialization import resource_selection,resource_collection
        fields,relations=resource_selection(self.model,fields,relations)
        result=await self.paginate(page,per_page)
        result["data"]=resource_collection(result["data"],model=self.model,fields=fields,relations=relations)
        return result

    def where_between(self,name,lower,upper):
        if lower is None or upper is None:raise ValueError("Invalid range")
        return self.where(column(self.model,name).between(lower,upper))

    async def exists(self):
        stmt=self._first_cap(self._scoped())
        if stmt._limit_clause.value==0:return False
        # The SQL EXISTS projection does not instantiate ORM models.
        return bool(await self.session.scalar(select(stmt.exists())))

    async def sole(self):
        scoped=self._scoped()
        if all(getattr(scoped,key) is None for key in ("_limit_clause","_offset_clause","_fetch_clause")):
            keys=tuple(inspect(self.model).primary_key)
            statement=scoped.order_by(None).with_only_columns(*keys,maintain_column_froms=True).distinct().limit(2)
            result=await self.session.execute(statement)
            try:identities=result.all()
            finally:result.close()
            if len(identities)!=1:raise ValueError("Expected exactly one model")
            scoped=scoped.where(*(key==value for key,value in zip(keys,identities[0],strict=True)))
        stmt=self._cap(scoped,1)
        if stmt._limit_clause.value==0:raise ValueError("Expected exactly one model")
        result=await self.session.scalars(stmt)
        try:
            rows=result.unique().all()
            if len(rows)!=1:raise ValueError("Expected exactly one model")
            return rows[0]
        finally:result.close()

    def _visible_column(self,name):
        if not isinstance(name,str) or name in set(getattr(self.model,"__hidden__",()))|{"password_hash","digest","secret"}:
            raise ValueError("Hidden or invalid projection field")
        return column(self.model,name)

    async def pluck(self,name,*,maximum=1000):
        from .database_async_session import async_pluck
        key=self._visible_column(name)
        stmt=self._scoped().with_only_columns(key,maintain_column_froms=True)
        return await async_pluck(self.session,stmt,limit=maximum)

    async def select_fields(self,*names,maximum=1000):
        from .database_async_session import async_select_rows
        if not 1<=len(names)<=64 or any(not isinstance(name,str) for name in names) or len(set(names))!=len(names):raise ValueError("Invalid projection")
        hidden=set(getattr(self.model,"__hidden__",())) | {"password_hash","digest","secret"}
        if hidden.intersection(names):raise ValueError("Hidden projection field")
        keys=[column(self.model,name).label(name) for name in names]
        return await async_select_rows(self.session,self._scoped().with_only_columns(*keys,maintain_column_froms=True),limit=maximum)

    async def aggregate(self,name,operation):
        functions={"sum":func.sum,"min":func.min,"max":func.max,"avg":func.avg}
        if not isinstance(operation,str) or operation not in functions:raise ValueError("Invalid aggregate")
        key=self._visible_column(name).label("value")
        source=self._aggregate_source(self._scoped().with_only_columns(key,maintain_column_froms=True)).subquery()
        return await self.session.scalar(select(functions[operation](source.c.value)))

    async def sum(self,name):
        return await self.aggregate(name,'sum')

    async def average(self,name):
        return await self.aggregate(name,'avg')

    async def minimum(self,name):
        return await self.aggregate(name,'min')

    async def maximum(self,name):
        return await self.aggregate(name,'max')

    async def count_non_null(self,name):
        return (await self.aggregate_many({'result':(name,'count')}))['result']

    async def count_distinct(self,name):
        return (await self.aggregate_many({'result':(name,'count_distinct')}))['result']

    async def count_null(self,name):
        return await self._count_null_projection(name)

    async def aggregate_or(self,name,operation,default):
        value=await self.aggregate(name,operation)
        return default if value is None else value

    async def column_span(self,name):
        result=await self.aggregate_many({'minimum':(name,'min'),'maximum':(name,'max')})
        return (result['minimum'],result['maximum'])

    async def doesnt_exist(self):
        return not await self.exists()

    async def _count_null_projection(self,name):
        key=self._visible_column(name).label("value")
        source=self._aggregate_source(self._scoped().with_only_columns(key,maintain_column_froms=True)).subquery()
        return await self.session.scalar(select(func.count()).select_from(source).where(source.c.value.is_(None)))


    async def null_profile(self, names):
        """Compute null and non-null counts in one scoped aggregate statement."""
        if not isinstance(names, (list, tuple)) or not 1 <= len(names) <= 32 or any(
                not isinstance(name, str) for name in names) or len(set(names)) != len(names):
            raise ValueError("Invalid column selection")
        attrs = [self._visible_column(name).label(f"field_{i}") for i, name in enumerate(names)]
        source = self._aggregate_source(self._scoped().with_only_columns(
            *attrs, maintain_column_froms=True)).subquery()
        result = await self.session.execute(select(func.count(), *(func.count(col) for col in source.c))
                                            .select_from(source))
        try:
            row = result.one()
            return {name: {"rows": row[0], "null": row[0] - count, "non_null": count}
                    for name, count in zip(names, row[1:], strict=True)}
        finally:
            result.close()

    async def aggregate_many(self,metrics):
        """Evaluate named metrics over the same scoped row window."""
        import re
        if not isinstance(metrics,dict) or not 1<=len(metrics)<=32:raise ValueError("Invalid metrics")
        operations={"sum":func.sum,"avg":func.avg,"min":func.min,"max":func.max,"count":func.count,"count_distinct":func.count}
        fields=[];specs=[]
        for alias,spec in metrics.items():
            if not isinstance(alias,str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,62}",alias) or not isinstance(spec,(list,tuple)) or len(spec)!=2:
                raise ValueError("Invalid metric")
            name,op=spec
            if not isinstance(op,str) or op not in operations:raise ValueError("Invalid aggregate")
            attr=self._visible_column(name)
            label=f"metric_{len(fields)}"
            fields.append(attr.label(label));specs.append((alias,label,op))
        source=self._aggregate_source(self._scoped().with_only_columns(*fields,maintain_column_froms=True)).subquery()
        expressions=[]
        for alias,label,op in specs:
            value=source.c[label]
            expressions.append(operations[op](value.distinct() if op=="count_distinct" else value).label(alias))
        result=await self.session.execute(select(*expressions))
        try:return dict(result.mappings().one())
        finally:result.close()

    def where_any(self,*conditions):
        from sqlalchemy import or_
        if not 1<=len(conditions)<=100:raise ValueError("Invalid OR predicates")
        return self.where(or_(*(predicate(c) for c in conditions)))

    def where_not_equal(self,name,value):
        if value is None:return self.where_not_null(name)
        return self.where(column(self.model,name)!=value)

    def where_greater_than(self,name,value):
        if value is None:raise ValueError("Comparison requires a value")
        return self.where(column(self.model,name) > value)

    def where_greater_or_equal(self,name,value):
        if value is None:raise ValueError("Comparison requires a value")
        return self.where(column(self.model,name) >= value)

    def where_less_than(self,name,value):
        if value is None:raise ValueError("Comparison requires a value")
        return self.where(column(self.model,name) < value)

    def where_less_or_equal(self,name,value):
        if value is None:raise ValueError("Comparison requires a value")
        return self.where(column(self.model,name) <= value)

    def where_half_open(self,name,lower,upper):
        if lower is None or upper is None:raise ValueError("Invalid range")
        key=column(self.model,name)
        return self.where(key>=lower,key<upper)

    def where_not_between(self,name,lower,upper):
        if lower is None or upper is None:raise ValueError("Invalid range")
        return self.where(~column(self.model,name).between(lower,upper))

    def where_contains(self,name,value,*,insensitive=False):
        if not isinstance(value,str) or not 1<=len(value)<=1024 or type(insensitive) is not bool:raise ValueError("Invalid text filter")
        key=column(self.model,name)
        return self.where(key.icontains(value,autoescape=True) if insensitive else key.contains(value,autoescape=True))

    def where_empty_string(self,name):
        return self.where(column(self.model,name)=="")

    def where_not_empty_string(self,name):
        return self.where(column(self.model,name)!="")

    def where_lower_equal(self,name,value):
        if not isinstance(value,str):raise TypeError("Expected string")
        return self.where(func.lower(column(self.model,name))==func.lower(value))

    def where_length_between(self,name,minimum,maximum):
        if any(type(v) is not int for v in (minimum,maximum)) or not 0<=minimum<=maximum:
            raise ValueError("Invalid length range")
        return self.where(func.length(column(self.model,name)).between(minimum,maximum))

    def where_trimmed_equal(self,name,value):
        if not isinstance(value,str):raise TypeError("Expected string")
        return self.where(func.trim(column(self.model,name))==value)

    def where_starts_with(self,name,value):
        if not isinstance(value,str) or not 1<=len(value)<=1024:raise ValueError("Invalid text filter")
        return self.where(column(self.model,name).startswith(value,autoescape=True))

    def where_not_contains(self,name,value,*,insensitive=False):
        if not isinstance(value,str) or not 1<=len(value)<=1024 or type(insensitive) is not bool:
            raise ValueError("Invalid text filter")
        key=column(self.model,name)
        return self.where(~(key.icontains(value,autoescape=True) if insensitive else key.contains(value,autoescape=True)))

    def where_not_starts_with(self,name,value):
        if not isinstance(value,str) or not 1<=len(value)<=1024:raise ValueError("Invalid text filter")
        return self.where(~column(self.model,name).startswith(value,autoescape=True))

    def where_not_ends_with(self,name,value):
        if not isinstance(value,str) or not 1<=len(value)<=1024:raise ValueError("Invalid text filter")
        return self.where(~column(self.model,name).endswith(value,autoescape=True))

    def where_like(self,name,pattern,*,insensitive=False):
        if not isinstance(pattern,str) or len(pattern)>1024 or type(insensitive) is not bool:
            raise ValueError("Invalid LIKE pattern")
        key=column(self.model,name)
        return self.where(key.ilike(pattern) if insensitive else key.like(pattern))

    def where_length_equal(self,name,length):
        if type(length) is not int or length<0:raise ValueError("Invalid length")
        return self.where(func.length(column(self.model,name))==length)

    def where_ends_with(self,name,value):
        if not isinstance(value,str) or not 1<=len(value)<=1024:raise ValueError("Invalid text filter")
        return self.where(column(self.model,name).endswith(value,autoescape=True))

    def where_null_all(self,names):
        if not isinstance(names,(list,tuple)) or not 1<=len(names)<=64 or any(not isinstance(n,str) for n in names) or len(set(names))!=len(names):raise ValueError("Invalid column selection")
        return self.where(*(column(self.model,n).is_(None) for n in names))

    def where_null_any(self,names):
        if not isinstance(names,(list,tuple)) or not 1<=len(names)<=64 or any(not isinstance(n,str) for n in names) or len(set(names))!=len(names):raise ValueError("Invalid column selection")
        return self.where_any(*(column(self.model,n).is_(None) for n in names))

    def where_not_null_all(self,names):
        if not isinstance(names,(list,tuple)) or not 1<=len(names)<=64 or any(not isinstance(n,str) for n in names) or len(set(names))!=len(names):
            raise ValueError("Invalid column selection")
        return self.where(*(column(self.model,n).is_not(None) for n in names))

    def where_not_null_any(self,names):
        if not isinstance(names,(list,tuple)) or not 1<=len(names)<=64 or any(not isinstance(n,str) for n in names) or len(set(names))!=len(names):
            raise ValueError("Invalid column selection")
        return self.where_any(*(column(self.model,n).is_not(None) for n in names))

    def where_true(self,name):
        return self.where(column(self.model,name).is_(True))

    def where_false(self,name):
        return self.where(column(self.model,name).is_(False))

    def where_distinct_from(self,name,value):
        return self.where(column(self.model,name).is_distinct_from(value))

    def reorder(self,name,*,descending=False):
        return self._new(self.statement.order_by(None)).order(name,descending=descending)

    async def value(self,name):
        from .database_async_session import async_first_row
        key=self._visible_column(name).label("value")
        row=await async_first_row(self.session,self._scoped().with_only_columns(key,maintain_column_froms=True))
        return None if row is None else row["value"]

    async def value_or_fail(self,name):
        from .database_async_session import async_first_row
        key=self._visible_column(name).label("value")
        row=await async_first_row(self.session,self._scoped().with_only_columns(key,maintain_column_froms=True))
        if row is None:raise LookupError("Model not found")
        return row["value"]

    async def sole_value(self,name):
        from .database_async_session import async_scalar_value
        key=self._visible_column(name).label("value")
        return await async_scalar_value(self.session,self._scoped().with_only_columns(key,maintain_column_froms=True))

    async def pluck_tuples(self,names,*,maximum=1000):
        if not isinstance(names,(list,tuple)):raise ValueError("Invalid projection")
        names=tuple(names)
        rows=await self.select_fields(*names,maximum=maximum)
        return [tuple(row[name] for name in names) for row in rows]

    async def pluck_map(self,value_column,key_column,*,maximum=1000):
        if not isinstance(key_column,str) or not isinstance(value_column,str):
            raise ValueError("Invalid projection")
        names=(key_column,) if key_column==value_column else (key_column,value_column)
        rows=await self.select_fields(*names,maximum=maximum)
        result={}
        for row in rows:
            key=row[key_column]
            try:invalid=key is None or key in result
            except TypeError:raise ValueError("Unhashable projection key") from None
            if invalid:raise ValueError("Duplicate or null key")
            result[key]=row[value_column]
        return result

    async def first_n(self,count):
        if type(count) is not int or not 0<=count<=10000:raise ValueError("Invalid row count")
        if count==0:return []
        statement=self._scoped()
        # Validate existing row windows without applying a new SQL row limit:
        # duplicate join rows must not consume the distinct model budget.
        self._cap(statement,count)
        if statement._limit_clause is not None and statement._limit_clause.value==0:return []
        result=await self.session.stream_scalars(statement)
        try:
            rows=[]
            async for row in result.unique():
                rows.append(row)
                if len(rows)==count:break
            return rows
        finally:await result.close()

    def where_not_distinct_from(self,name,value):
        return self.where(column(self.model,name).is_not_distinct_from(value))

    def where_key_not(self,identity):
        return self.where_keys_not([identity])

    def where_all(self,*conditions):
        if not 1<=len(conditions)<=100:raise ValueError("Invalid predicates")
        return self.where(*conditions)

    def where_none(self,*conditions):
        from sqlalchemy import or_
        if not 1<=len(conditions)<=100:raise ValueError("Invalid predicates")
        return self.where(~or_(*(predicate(c) for c in conditions)))

    async def stream_fields(self,*names,maximum=1000):
        from contextlib import aclosing
        from .database_async_session import async_stream_rows
        if not 1<=len(names)<=64 or any(not isinstance(n,str) for n in names) or len(set(names))!=len(names):raise ValueError("Invalid projection")
        hidden=set(getattr(self.model,"__hidden__",())) | {"password_hash","digest","secret"}
        if hidden.intersection(names):raise ValueError("Hidden projection field")
        keys=[column(self.model,name).label(name) for name in names]
        stmt=self._scoped().with_only_columns(*keys,maintain_column_froms=True)
        async with aclosing(async_stream_rows(self.session,stmt,limit=maximum)) as rows:
            async for row in rows:yield row

    @staticmethod
    def _aggregate_source(stmt):
        # ORDER BY can affect which rows are selected by LIMIT/OFFSET.
        if stmt._limit_clause is not None or stmt._offset_clause is not None or stmt._fetch_clause is not None:return stmt
        return stmt.order_by(None)

    def _require_unwindowed(self):
        if any(getattr(self.statement,n) is not None for n in ("_limit_clause","_offset_clause","_fetch_clause")):
            raise ValueError("Query already has a row window")

    def where_year(self,name,year):
        from datetime import date,datetime
        from sqlalchemy import Date,DateTime
        if type(year) is not int or not 1<=year<=9999:
            raise ValueError("Invalid year")
        key=column(self.model,name)
        if isinstance(key.type,DateTime):
            if year==9999:return self.where(key>=datetime(year,1,1),key<=datetime.max)
            return self.where(key>=datetime(year,1,1),key<datetime(year+1,1,1))
        if isinstance(key.type,Date):
            if year==9999:return self.where(key>=date(year,1,1),key<=date.max)
            return self.where(key>=date(year,1,1),key<date(year+1,1,1))
        raise TypeError("Expected date or datetime column")

    def where_month(self,name,month):
        return self._calendar_part(name,'month',month,1,12)

    def where_day(self,name,day):
        return self._calendar_part(name,'day',day,1,31)

    def where_date(self,name,day):
        from datetime import date,datetime,timedelta
        from sqlalchemy import Date,DateTime
        key=column(self.model,name)
        if not isinstance(day,date) or isinstance(day,datetime):raise ValueError('Expected date')
        if isinstance(key.type,DateTime):
            start=datetime.combine(day,datetime.min.time())
            if day==date.max:
                return self.where(key>=start,key<=datetime.max)
            return self.where(key>=start,key<start+timedelta(days=1))
        if not isinstance(key.type,Date):raise TypeError('Expected date column')
        return self.where(key==day)

    def where_time(self,name,value):
        from datetime import time
        from sqlalchemy import Time,DateTime,extract
        key=column(self.model,name)
        if not isinstance(value,time) or value.tzinfo is not None:raise ValueError('Expected naive time')
        if isinstance(key.type,Time):return self.where(key==value)
        if not isinstance(key.type,DateTime):raise TypeError('Expected temporal column')
        if value.microsecond:raise ValueError('Expected whole seconds')
        return self.where(extract('hour',key)==value.hour,extract('minute',key)==value.minute,extract('second',key)==value.second)

    def latest(self,name='created_at'):
        return self.reorder(name,descending=True)

    def oldest(self,name='created_at'):
        return self.reorder(name)

    def order_by_nulls(self,name,*,descending=False,nulls_first=False):
        if type(descending) is not bool or type(nulls_first) is not bool:raise ValueError('Expected booleans')
        key=column(self.model,name)
        ordering=key.desc() if descending else key.asc()
        return self._new(self.statement.order_by(ordering.nulls_first() if nulls_first else ordering.nulls_last()))

    def reorder_many(self,ordering):
        if not isinstance(ordering,(list,tuple)) or not 1<=len(ordering)<=16:raise ValueError('Invalid ordering')
        query=self._new(self.statement.order_by(None))
        seen=set()
        for item in ordering:
            if not isinstance(item,(list,tuple)) or len(item)!=2:raise ValueError('Invalid ordering entry')
            name,descending=item
            if not isinstance(name,str) or type(descending) is not bool or name in seen:
                raise ValueError('Invalid ordering column or direction')
            seen.add(name)
            query=query.order(name,descending=descending)
        return query

    def where_modulo(self,name,divisor,remainder=0):
        if type(divisor) is not int or divisor<=0 or type(remainder) is not int or not 0<=remainder<divisor:raise ValueError('Invalid modulo')
        return self.where(column(self.model,name)%divisor==remainder)

    def _calendar_part(self,name,part,value,minimum,maximum):
        from sqlalchemy import Date,DateTime,extract
        key=column(self.model,name)
        if not isinstance(key.type,(Date,DateTime)):raise TypeError("Expected temporal column")
        if type(value) is not int or not minimum<=value<=maximum:raise ValueError("Invalid calendar component")
        return self.where(extract(part,key)==value)

    def limit(self,number):
        if type(number) is not int or not 0<=number<=10000:raise ValueError("Invalid limit")
        return self._new(self.statement.limit(number))

    def offset(self,number):
        if type(number) is not int or not 0<=number<=1000000:raise ValueError("Invalid offset")
        return self._new(self.statement.offset(number))

    def without_window(self):
        return self._new(self.statement.limit(None).offset(None).fetch(None))

    async def distinct_values(self,name,*,maximum=1000):
        from .database_async_session import async_pluck
        self._require_unwindowed()
        key=self._visible_column(name)
        stmt=self._scoped().with_only_columns(key,maintain_column_froms=True).order_by(None).distinct().order_by(key)
        return await async_pluck(self.session,stmt,limit=maximum)

    async def count_by(self,name,*,maximum=1000):
        from .database_async_session import async_select_rows
        key=self._visible_column(name).label("value")
        source=self._aggregate_source(self._scoped().with_only_columns(key,maintain_column_froms=True)).subquery()
        stmt=select(source.c.value,func.count().label("count")).group_by(source.c.value).order_by(source.c.value)
        return await async_select_rows(self.session,stmt,limit=maximum)

    async def first_or_fail(self):
        row=await self.first()
        if row is None:raise LookupError("Model not found")
        return row

    async def find_or_fail(self,identity):
        return await self.where_key(identity).first_or_fail()

    async def chunks_by_id(self,*,size=100,maximum=10000):
        """Bound keyset iteration by the initial highest scoped integer PK.

        Caller owns session/transaction isolation. Concurrent changes can affect
        membership; the high watermark alone does not guarantee a snapshot.
        The maximum counts selected identities, even if hydration finds no row.
        """
        from .orm_tools import _integer_pk
        if type(size) is not int or not 1<=size<=1000 or type(maximum) is not int or not 1<=maximum<=1000000:
            raise ValueError("Invalid chunk budget")
        self._require_unwindowed()
        pk=_integer_pk(self.model)
        stmt=self._scoped().order_by(None)
        keys=stmt.with_only_columns(pk,maintain_column_froms=True).subquery()
        high=await self.session.scalar(select(func.max(keys.c[0])))
        if high is None:return
        last=None;total=0
        while True:
            page=stmt.where(pk<=high)
            if last is not None:page=page.where(pk>last)
            limit=min(size,maximum-total+1)
            key_result=await self.session.scalars(page.with_only_columns(pk,maintain_column_froms=True).distinct().order_by(pk).limit(limit))
            try:identities=key_result.all()
            finally:key_result.close()
            if not identities:return
            total+=len(identities)
            if total>maximum:raise ValueError("Row budget exceeded")
            last=identities[-1]
            result=await self.session.scalars(stmt.where(pk.in_(identities)).order_by(pk))
            try:rows=result.unique().all()
            finally:result.close()
            if rows:yield rows
            if last>=high:return

    async def lazy_by_id(self,**options):
        from contextlib import aclosing
        async with aclosing(self.chunks_by_id(**options)) as chunks:
            async for rows in chunks:
                for row in rows:yield row

    async def authorized_fields(self,*names,actor,authorize,maximum=1000):
        if type(maximum) is not int or not 1<=maximum<=10000:raise ValueError("Invalid row budget")
        from inspect import isawaitable,iscoroutine,isasyncgen,isgenerator
        if not 1<=len(names)<=64 or any(not isinstance(n,str) for n in names) or len(set(names))!=len(names):raise ValueError("Invalid projection")
        for name in names:self._visible_column(name)
        if actor is None or not callable(authorize):raise PermissionError("Projection denied")
        for name in names:
            allowed=authorize(actor,self.model,name)
            if isawaitable(allowed):allowed=await allowed
            if iscoroutine(allowed):allowed.close()
            elif isasyncgen(allowed):await allowed.aclose()
            elif isgenerator(allowed):allowed.close()
            if allowed is not True:raise PermissionError("Projection denied")
        return await self.select_fields(*names,maximum=maximum)

def async_query(model,session):
    return AsyncQuery(model,session)
