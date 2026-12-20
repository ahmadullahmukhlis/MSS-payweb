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
