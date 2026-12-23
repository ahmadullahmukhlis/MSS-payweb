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

    def where_equal(self,field,value):
        return self.where(field,'eq',value)

    def where_not_equal(self,field,value):
        return self.where(field,'ne',value)

    def where_in(self,field,values):
        return self.where(field,'in',values)

    def where_between(self,field,lower,upper):
        if type(lower) is not type(upper) or lower>upper:raise ValueError('Invalid range')
        return self.where(field,'gte',lower).where(field,'lte',upper)

    def where_all(self,clauses):
        if not isinstance(clauses,(tuple,list)) or len(clauses)>16:raise ValueError('Invalid clauses')
        return Query(self.store,(*self.filters,*tuple(clauses)))

    def without_field(self,field):
        if field not in self.store.fields:raise ValueError('Unknown field')
        return Query(self.store,tuple(c for c in self.filters if c[0]!=field))

    def clear_filters(self):
        return Query(self.store)

    def filter_fields(self):
        return tuple(dict.fromkeys(c[0] for c in self.filters))

    def count_matches(self):
        return self.store.collection.count_documents(self.predicate())

    def combine(self,other):
        if not isinstance(other,Query) or other.store is not self.store:raise ValueError('Queries must share the same repository')
        return Query(self.store,(*self.filters,*other.filters))
