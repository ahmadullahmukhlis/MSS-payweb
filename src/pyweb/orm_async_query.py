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

def async_query(model,session):
    return AsyncQuery(model,session)
