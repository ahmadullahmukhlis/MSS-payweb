from sqlalchemy import select,func,inspect
from .database import Model,SoftDeletes
from .orm_tools import global_predicates,column,predicate

class AsyncQuery:
    def __init__(self,model,session,statement=None):
        if not isinstance(model,type) or not issubclass(model,Model):raise TypeError("Expected model")
        self.model=model
        self.session=session
        self.statement=select(model) if statement is None else statement
    def _new(self,stmt):
        return AsyncQuery(self.model,self.session,stmt)
    def _scoped(self):
        stmt=self.statement.where(*global_predicates(self.model,self.session.sync_session))
        if issubclass(self.model,SoftDeletes):stmt=stmt.where(self.model.deleted_at.is_(None))
        return stmt
    def where(self,*conditions):
        return self._new(self.statement.where(*(predicate(c) for c in conditions)))
    def where_equal(self,**values):
        return self.where(*(column(self.model,k)==v for k,v in values.items()))
    def where_key(self,identity):
        keys=inspect(self.model).primary_key
        values=identity if isinstance(identity,tuple) else (identity,)
        if len(keys)!=len(values) or any(v is None for v in values):raise ValueError("Invalid identity")
        return self.where(*(k==v for k,v in zip(keys,values,strict=True)))
    def order(self,name,*,descending=False):
        if type(descending) is not bool:raise TypeError("Expected boolean")
        key=column(self.model,name)
        return self._new(self.statement.order_by(key.desc() if descending else key.asc()))
    async def all(self,*,maximum=1000):
        if type(maximum) is not int or not 1<=maximum<=10000:raise ValueError("Invalid row budget")
        result=await self.session.scalars(self._scoped().limit(maximum+1))
        rows=result.unique().all()
        if len(rows)>maximum:raise ValueError("Row budget exceeded")
        return rows
    async def first(self):
        return (await self.session.scalars(self._scoped().limit(1))).first()
    async def find(self,identity):
        return await self.where_key(identity).first()
    async def count(self):
        return await self.session.scalar(select(func.count()).select_from(self._scoped().order_by(None).subquery()))
    async def page(self,number=1,size=20):
        if type(number) is not int or not 1<=number<=100000 or type(size) is not int or not 1<=size<=100:raise ValueError("Invalid page")
        stmt=self._scoped().order_by(*inspect(self.model).primary_key).offset((number-1)*size).limit(size+1)
        rows=(await self.session.scalars(stmt)).unique().all()
        return {"items":rows[:size],"page":number,"has_more":len(rows)>size}

    def where_in(self,name,values):
        if not isinstance(values,(tuple,list)) or len(values)>1000 or any(v is None for v in values):
            raise ValueError("Invalid membership values")
        return self.where(column(self.model,name).in_(values))

    def where_not_in(self,name,values):
        if not isinstance(values,(tuple,list)) or len(values)>1000 or any(v is None for v in values):
            raise ValueError("Invalid membership values")
        return self.where(column(self.model,name).not_in(values))

    def where_null(self,name):
        return self.where(column(self.model,name).is_(None))

    def where_not_null(self,name):
        return self.where(column(self.model,name).is_not(None))

    def where_between(self,name,lower,upper):
        if lower is None or upper is None:raise ValueError("Invalid range")
        return self.where(column(self.model,name).between(lower,upper))

    async def exists(self):
        return await self.first() is not None

    async def sole(self):
        rows=(await self.session.scalars(self._scoped().limit(2))).unique().all()
        if len(rows)!=1:raise ValueError("Expected exactly one model")
        return rows[0]

    async def pluck(self,name,*,maximum=1000):
        from .database_async_session import async_pluck
        key=column(self.model,name)
        stmt=self._scoped().with_only_columns(key,maintain_column_froms=True)
        return await async_pluck(self.session,stmt,limit=maximum)

    async def select_fields(self,*names,maximum=1000):
        from .database_async_session import async_select_rows
        if not 1<=len(names)<=64 or len(set(names))!=len(names):raise ValueError("Invalid projection")
        hidden=set(getattr(self.model,"__hidden__",())) | {"password_hash","digest","secret"}
        if hidden.intersection(names):raise ValueError("Hidden projection field")
        keys=[column(self.model,name).label(name) for name in names]
        return await async_select_rows(self.session,self._scoped().with_only_columns(*keys,maintain_column_froms=True),limit=maximum)

    async def aggregate(self,name,operation):
        functions={"sum":func.sum,"min":func.min,"max":func.max,"avg":func.avg}
        if operation not in functions:raise ValueError("Invalid aggregate")
        key=column(self.model,name).label("value")
        source=self._scoped().with_only_columns(key,maintain_column_froms=True).order_by(None).subquery()
        return await self.session.scalar(select(functions[operation](source.c.value)))

    def where_any(self,*conditions):
        from sqlalchemy import or_
        if not 1<=len(conditions)<=100:raise ValueError("Invalid OR predicates")
        return self.where(or_(*(predicate(c) for c in conditions)))

    def where_not_equal(self,name,value):
        if value is None:return self.where_not_null(name)
        return self.where(column(self.model,name)!=value)

    def where_not_between(self,name,lower,upper):
        if lower is None or upper is None:raise ValueError("Invalid range")
        return self.where(~column(self.model,name).between(lower,upper))

    def where_contains(self,name,value,*,insensitive=False):
        if not isinstance(value,str) or not 1<=len(value)<=1024 or type(insensitive) is not bool:raise ValueError("Invalid text filter")
        key=column(self.model,name)
        return self.where(key.icontains(value,autoescape=True) if insensitive else key.contains(value,autoescape=True))

    def where_starts_with(self,name,value):
        if not isinstance(value,str) or not 1<=len(value)<=1024:raise ValueError("Invalid text filter")
        return self.where(column(self.model,name).startswith(value,autoescape=True))

    def where_ends_with(self,name,value):
        if not isinstance(value,str) or not 1<=len(value)<=1024:raise ValueError("Invalid text filter")
        return self.where(column(self.model,name).endswith(value,autoescape=True))

    def where_null_all(self,names):
        if not isinstance(names,(list,tuple)) or not 1<=len(names)<=64 or any(not isinstance(n,str) for n in names) or len(set(names))!=len(names):raise ValueError("Invalid column selection")
        return self.where(*(column(self.model,n).is_(None) for n in names))

    def where_null_any(self,names):
        if not isinstance(names,(list,tuple)) or not 1<=len(names)<=64 or any(not isinstance(n,str) for n in names) or len(set(names))!=len(names):raise ValueError("Invalid column selection")
        return self.where_any(*(column(self.model,n).is_(None) for n in names))

    def reorder(self,name,*,descending=False):
        return self._new(self.statement.order_by(None)).order(name,descending=descending)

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

def async_query(model,session):
    return AsyncQuery(model,session)
