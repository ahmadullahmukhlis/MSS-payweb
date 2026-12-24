"""Optional PyMongo document repository with explicit projections and tenant scopes."""
import json
import re
import secrets
from copy import deepcopy

def _key(value):
    if not isinstance(value,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,100}",value):
        raise ValueError("Invalid document identity")
    return value

def _fields(values,allowed):
    if not isinstance(values,dict) or not values or not values.keys()<=allowed:
        raise ValueError("Unexpected document fields")
    if any(type(v) not in (str,int,float,bool,type(None)) for v in values.values()):
        raise ValueError("Only JSON scalar field values supported")
    if any(type(v) is int and not -(2**63)<=v<2**63 for v in values.values()):
        raise ValueError("Integer outside BSON range")
    if len(json.dumps(values,allow_nan=False).encode())>65536:
        raise ValueError("Document too large")
    return deepcopy(values)

class Documents:
    def __init__(self,collection,tenant,*,fields):
        self.collection,self.tenant=collection,_key(tenant)
        if not isinstance(fields,(list,tuple,set,frozenset)) or any(not isinstance(f,str) for f in fields):
            raise ValueError("Invalid field catalog")
        self.fields=frozenset(fields)
        if len(self.fields)!=len(fields):raise ValueError("Duplicate field catalog entries")
        if not self.fields or len(self.fields)>64 or any(not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,79}",f) or f in {"tenant","version","id"} for f in self.fields):
            raise ValueError("Invalid field catalog")
        self.projection={"_id":1,"version":1,**{f:1 for f in self.fields}}

    def mutate_atomic(self, mutations, **options):
        """Apply an authorized optimistic batch in a MongoDB transaction."""
        from .mongo_atomic_mutations import mutate_documents
        return mutate_documents(self,mutations,**options)

    def ensure_indexes(self):
        self.collection.create_index([("tenant",1),("_id",1)])

    def _scope(self,identity):
        return {"tenant":self.tenant,"_id":self.tenant+":"+_key(identity)}

    def _public(self,row):
        if row is None: return None
        if not isinstance(row,dict):raise ValueError("Invalid stored document")
        identity,version=row.get("_id"),row.get("version")
        prefix=self.tenant+":"
        if not isinstance(identity,str) or not identity.startswith(prefix):
            raise ValueError("Invalid stored identity")
        identity=_key(identity[len(prefix):])
        if type(version) is not int or not 0<=version<2**53:
            raise ValueError("Invalid stored version")
        values={f:row[f] for f in self.fields if f in row}
        if values:values=_fields(values,self.fields)
        return {"id":identity,"version":version,**values}

    def create(self,values,*,identity=None):
        identity=secrets.token_hex(16) if identity is None else _key(identity)
        document={**self._scope(identity),"version":0,**_fields(values,self.fields)}
        self.collection.insert_one(document)
        return identity

    def create_many(self,documents):
        """Validate an entire batch before inserting generated tenant-scoped identities."""
        if not isinstance(documents,(list,tuple)) or not 1<=len(documents)<=100:
            raise ValueError("Invalid document batch")
        rows=[];identities=[]
        for values in documents:
            identity=secrets.token_hex(16)
            identities.append(identity)
            rows.append({**self._scope(identity),"version":0,**_fields(values,self.fields)})
        if len(json.dumps(rows,allow_nan=False).encode())>1048576:
            raise ValueError("Document batch too large")
        self.collection.insert_many(rows,ordered=True)
        return identities

    def get(self,identity):
        scope=self._scope(identity)
        return self._public(self.collection.find_one(scope,self.projection))

    def get_many(self,identities):
        """Fetch a bounded batch of distinct identities in caller order."""
        if not isinstance(identities,(list,tuple)) or len(identities)>100:raise ValueError("Invalid identity batch")
        keys=[_key(identity) for identity in identities]
        if len(set(keys))!=len(keys):raise ValueError("Duplicate identities")
        if not keys:return []
        rows=self.collection.find({"tenant":self.tenant,"_id":{"$in":[self.tenant+":"+key for key in keys]}},self.projection)
        result={}
        for row in rows:
            item=self._public(row)
            if item["id"] not in keys or item["id"] in result:raise ValueError("Invalid returned identity")
            result[item["id"]]=item
        return [result[key] for key in keys if key in result]

    def update(self,identity,version,values):
        if type(version) is not int or not 0<=version<2**53-1:
            raise ValueError("Invalid document version")
        result=self.collection.update_one({**self._scope(identity),"version":version},
            {"$set":_fields(values,self.fields),"$inc":{"version":1}})
        return result.matched_count==1

    def replace(self,identity,version,values):
        """Replace all application fields while preserving tenant identity and version fencing."""
        if type(version) is not int or not 0<=version<2**53-1:raise ValueError("Invalid document version")
        scope=self._scope(identity)
        document={**scope,"version":version+1,**_fields(values,self.fields)}
        return self.collection.replace_one({**scope,"version":version},document).matched_count==1

    def unset(self,identity,version,fields):
        """Remove explicitly permitted fields using optimistic version control."""
        if type(version) is not int or not 0<=version<2**53-1:raise ValueError("Invalid document version")
        if not isinstance(fields,(list,tuple)) or not 1<=len(fields)<=64 or any(not isinstance(f,str) or f not in self.fields for f in fields) or len(set(fields))!=len(fields):
            raise ValueError("Invalid field selection")
        result=self.collection.update_one({**self._scope(identity),"version":version},
            {"$unset":{f:"" for f in fields},"$inc":{"version":1}})
        return result.matched_count==1

    def remove(self,identity,version):
        if type(version) is not int or not 0<=version<2**53-1: raise ValueError("Invalid version")
        return self.collection.delete_one({**self._scope(identity),"version":version}).deleted_count==1

    def exists(self,identity):
        """Check existence without retrieving user document fields."""
        return self.collection.find_one(self._scope(identity),{"_id":1}) is not None

    def count(self,*,filters=None,present_fields=None):
        """Count documents within the tenant using optional scalar equality filters."""
        query={"tenant":self.tenant}
        if filters is not None:
            query.update(_fields(filters,self.fields))
        if present_fields is not None:
            if not isinstance(present_fields,(list,tuple)) or not 1<=len(present_fields)<=64 or any(not isinstance(f,str) or f not in self.fields for f in present_fields) or len(set(present_fields))!=len(present_fields):
                raise ValueError("Invalid field selection")
            query={"$and":[query,{f:{"$exists":True} for f in present_fields}]}
        return self.collection.count_documents(query)
    def page(self,*,after=None,limit=20,filters=None,descending=False,present_fields=None):
        if type(descending) is not bool:raise ValueError("Invalid sort direction")
        if type(limit) is not int or not 1<=limit<=100: raise ValueError("Invalid page size")
        query={"tenant":self.tenant}
        if filters is not None:query.update(_fields(filters,self.fields))
        if after is not None: query["_id"]={"$lt" if descending else "$gt":self._scope(after)["_id"]}
        if present_fields is not None:
            if not isinstance(present_fields,(list,tuple)) or not 1<=len(present_fields)<=64 or any(not isinstance(f,str) or f not in self.fields for f in present_fields) or len(set(present_fields))!=len(present_fields):
                raise ValueError("Invalid field selection")
            query={"$and":[query,{f:{"$exists":True} for f in present_fields}]}
        rows=list(self.collection.find(query,self.projection).sort("_id",-1 if descending else 1).limit(limit+1))
        items=[self._public(row) for row in rows[:limit]]
        return {"data":items,"next_after":items[-1]["id"] if len(rows)>limit else None}
