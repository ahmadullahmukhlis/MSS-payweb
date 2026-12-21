from dataclasses import dataclass
from collections.abc import Mapping
from starlette.responses import JSONResponse
@dataclass(frozen=True)
class ProblemDetails:
    status:int
    title:str
    detail:str|None=None
    type:str="about:blank"
    def __post_init__(self):
        if type(self.status) is not int or not 400<=self.status<=599 or not isinstance(self.title,str) or not self.title or not isinstance(self.type,str) or not self.type or (self.detail is not None and not isinstance(self.detail,str)): raise ValueError("Invalid problem")
    def as_dict(self,extensions=None):
        if extensions is not None and (not isinstance(extensions,Mapping) or any(not isinstance(k,str) or k in ("status","title","detail","type","instance") for k in extensions)): raise ValueError("Invalid extensions")
        result={"status":self.status,"title":self.title,"type":self.type}
        if self.detail is not None: result["detail"]=self.detail
        result.update(extensions or {})
        return result
    def response(self,extensions=None):
        return JSONResponse(self.as_dict(extensions),status_code=self.status,media_type="application/problem+json")

    def with_detail(self, detail):
        return ProblemDetails(self.status,self.title,detail,self.type)

    def with_type(self, type_uri):
        return ProblemDetails(self.status,self.title,self.detail,type_uri)

    def is_client_error(self):
        return self.status<500

    def is_server_error(self):
        return self.status>=500

    @classmethod
    def from_status(cls,status,*,detail=None):
        from http import HTTPStatus
        return cls(status,HTTPStatus(status).phrase,detail)

    @classmethod
    def from_dict(cls,value):
        if not isinstance(value,Mapping) or not {"status","title"}<=value.keys() or set(value)-{"status","title","detail","type"}:
            raise ValueError("Invalid problem document")
        return cls(value["status"],value["title"],value.get("detail"),value.get("type","about:blank"))

    def to_json(self,extensions=None,*,maximum=65536):
        import json
        if type(maximum) is not int or not 1<=maximum<=1048576:
            raise ValueError("Invalid problem budget")
        raw=json.dumps(self.as_dict(extensions),allow_nan=False,ensure_ascii=False,separators=(",",":"))
        if len(raw.encode("utf-8"))>maximum:
            raise ValueError("Problem document too large")
        return raw

    @classmethod
    def from_json(cls,raw,*,maximum=65536):
        from .json_serialization import load_object
        return cls.from_dict(load_object(raw,max_bytes=maximum))

    def with_instance(self,instance,extensions=None):
        if not isinstance(instance,str) or not instance or len(instance)>2048 or any(ord(c)<33 or ord(c)>126 for c in instance):
            raise ValueError("Invalid instance URI")
        return {**self.as_dict(extensions),"instance":instance}

    def no_store_response(self,extensions=None):
        response=self.response(extensions)
        response.headers["Cache-Control"]="no-store"
        return response
