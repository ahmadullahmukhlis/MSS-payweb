from dataclasses import dataclass,field
from typing import Mapping
@dataclass(frozen=True)
class Problem:
    status:int
    title:str
    detail:str=""
    type:str="about:blank"
    instance:str|None=None
    extensions:Mapping=field(default_factory=dict)
    def __post_init__(self):
        if type(self.status) is not int or not 400<=self.status<=599:raise ValueError("Invalid problem status")
        if set(self.extensions)&{"status","title","detail","type","instance"}:raise ValueError("Reserved extension")
    def as_dict(self):
        result={"status":self.status,"title":self.title,"type":self.type}
        if self.detail:result["detail"]=self.detail
        if self.instance:result["instance"]=self.instance
        return {**result,**self.extensions}
def bad_request(detail=""):return Problem(400,"Bad Request",detail)
def unauthorized(detail=""):return Problem(401,"Unauthorized",detail)
def forbidden(detail=""):return Problem(403,"Forbidden",detail)
def not_found(detail=""):return Problem(404,"Not Found",detail)
def conflict(detail=""):return Problem(409,"Conflict",detail)
def gone(detail=""):return Problem(410,"Gone",detail)
def validation_problem(errors):return Problem(422,"Validation Failed",extensions={"errors":errors})
def too_many_requests(detail=""):return Problem(429,"Too Many Requests",detail)
def unavailable(detail=""):return Problem(503,"Service Unavailable",detail)
def internal_error():return Problem(500,"Internal Server Error")
def problem_response(problem,headers=None):
    from fastapi.responses import JSONResponse
    return JSONResponse(problem.as_dict(),status_code=problem.status,media_type="application/problem+json",headers=headers)
def problem_from_status(status):
    from http import HTTPStatus
    try:title=HTTPStatus(status).phrase
    except ValueError:title="Request Failed"
    return Problem(status,title)
