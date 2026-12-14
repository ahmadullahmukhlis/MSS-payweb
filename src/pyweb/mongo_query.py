"""Immutable typed filters over a tenant-scoped Documents repository."""
from dataclasses import dataclass
from .mongo_store import Documents,_fields

@dataclass(frozen=True)
class Query:
    store:Documents
    filters:tuple=()
    def __post_init__(self):
        if not isinstance(self.store,Documents) or not isinstance(self.filters,tuple) or len(self.filters)>16:
            raise ValueError("Invalid query")
        checked=[]
        for clause in self.filters:
            if not isinstance(clause,tuple) or len(clause)!=3:
                raise ValueError("Invalid filter clause")
            field,operator,value=clause
            checked.append(self._filter(field,operator,value))
        object.__setattr__(self,"filters",tuple(checked))

    def _filter(self,field,operator,value):
        if field not in self.store.fields or operator not in ("eq","ne","gt","gte","lt","lte","in"):raise ValueError("Unsupported filter")
        if operator=="in":
            if not isinstance(value,(list,tuple)) or not 1<=len(value)<=100:raise ValueError("Invalid membership list")
            value=tuple(_fields({field:v},self.store.fields)[field] for v in value)
        else:value=_fields({field:value},self.store.fields)[field]
        return field,operator,value

    def where(self,field,operator,value):
        return Query(self.store,(*self.filters,self._filter(field,operator,value)))

    def predicate(self,after=None):
        terms=[{"tenant":self.store.tenant}]
        if after is not None:terms.append({"_id":{"$gt":self.store._scope(after)["_id"]}})
        for field,operator,value in self.filters:
            terms.append({field:{"$"+operator:list(value) if operator=="in" else value}})
        return {"$and":terms}

    def page(self,*,after=None,limit=20):
        if type(limit) is not int or not 1<=limit<=100:raise ValueError("Invalid page size")
        rows=list(self.store.collection.find(self.predicate(after),self.store.projection).sort("_id",1).limit(limit+1))
        data=[self.store._public(row) for row in rows[:limit]]
        return {"data":data,"next_after":data[-1]["id"] if len(rows)>limit else None}
    def first(self):
        result=self.page(limit=1)["data"]
        return result[0] if result else None
    def exists(self):
        return self.first() is not None
