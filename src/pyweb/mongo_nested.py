"""Typed nested documents using complete replacement and optimistic versions."""
import json,secrets,re
from pydantic import BaseModel
from .mongo_store import _key
from .mongo_bson_values import stored_version,json_document

def _check(value,depth=0):
    if depth>12:raise ValueError("Document nesting too deep")
    if isinstance(value,dict):
        for k,v in value.items():
            if not isinstance(k,str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,79}",k):raise ValueError("Invalid nested key")
            _check(v,depth+1)
    elif isinstance(value,list):
        if len(value)>1000:raise ValueError("Array too large")
        for item in value:_check(item,depth+1)
    elif type(value) not in (str,int,float,bool,type(None)):raise ValueError("Unsupported value")
    elif type(value) is int and not -(2**63)<=value<2**63:raise ValueError("Integer outside BSON range")
class NestedDocuments:
    def __init__(self,collection,tenant,schema):
        if not isinstance(schema,type) or not issubclass(schema,BaseModel) or schema.model_config.get("extra")!="forbid":raise TypeError("Explicit strict schema required")
        self.collection,self.tenant,self.schema=collection,_key(tenant),schema
    def _scope(self,identity):return {"_id":self.tenant+":"+_key(identity),"tenant":self.tenant}
    def _data(self,value):
        _check(value)
        if len(json.dumps(value,allow_nan=False).encode())>65536:raise ValueError("Document too large")
        result=self.schema.model_validate(value,strict=True).model_dump(mode="json")
        _check(result)
        if len(json.dumps(result,allow_nan=False).encode())>65536:raise ValueError("Document too large")
        return result
    def create(self,value,*,identity=None):
        identity=secrets.token_hex(16) if identity is None else _key(identity)
        self.collection.insert_one({**self._scope(identity),"version":0,"document":self._data(value)})
        return identity
    def get(self,identity):
        row=self.collection.find_one(self._scope(identity),{"version":1,"document":1})
        if row is None:return None
        version=stored_version(row.get("version"))
        return {"id":identity,"version":version,"document":self._data(json_document(row["document"]))}
    def replace(self,identity,version,value):
        if type(version) is not int or not 0<=version<2**53-1:raise ValueError("Invalid version")
        return self.collection.update_one({**self._scope(identity),"version":version},{"$set":{"document":self._data(value)},"$inc":{"version":1}}).matched_count==1
    def remove(self,identity,version):
        if type(version) is not int or not 0<=version<2**53-1:raise ValueError("Invalid version")
        return self.collection.delete_one({**self._scope(identity),"version":version}).deleted_count==1
