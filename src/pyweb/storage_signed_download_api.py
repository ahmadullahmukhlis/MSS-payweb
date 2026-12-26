"""Explicit application-owned signed download issuance and redemption routes."""
from fastapi import APIRouter,Depends,HTTPException,Response
from pydantic import BaseModel,ConfigDict,Field
from .strict_account_json_route import strict_account_json_route
from .storage_signed_download import TemporaryDownloads
from .signed_urls import _path
from .orm_tools import sync_call

class DownloadRequest(BaseModel):
    model_config=ConfigDict(strict=True,extra="forbid")
    object:str=Field(min_length=1,max_length=1024)
    filename:str|None=Field(default=None,min_length=1,max_length=255)
    ttl:int=Field(default=300,ge=1,le=604800)

class BatchEntry(BaseModel):
    model_config=ConfigDict(strict=True,extra="forbid")
    object:str=Field(min_length=1,max_length=1024)
    filename:str|None=Field(default=None,min_length=1,max_length=255)

class BatchDownload(BaseModel):
    model_config=ConfigDict(strict=True,extra="forbid")
    entries:list[BatchEntry]=Field(min_length=1,max_length=50)
    ttl:int=Field(default=300,ge=1,le=604800)

def signed_download_router(service,current_user,subject_for,authorize,*,issue_path=None,max_batch_bytes=16777216):
    if type(max_batch_bytes) is not int or not 0<=max_batch_bytes<=16777216:raise ValueError("Invalid batch budget")
    if not isinstance(service,TemporaryDownloads) or not all(callable(value) for value in (current_user,subject_for,authorize)):
        raise TypeError("Expected signed download service and application policies")
    issue_path=_path(service.path.rstrip("/")+"/issue" if issue_path is None else issue_path)
    if issue_path==service.path:raise ValueError("Separate issuance path required")
    router=APIRouter(route_class=strict_account_json_route(max_bytes=131072,max_depth=6,max_nodes=500))
    @router.post(issue_path,status_code=201)
    def issue(data:DownloadRequest,response:Response,actor=Depends(current_user)):
        response.headers["Cache-Control"]="private, no-store"
        response.headers["Referrer-Policy"]="no-referrer"
        if actor is None:raise HTTPException(404,"Not found")
        if data.ttl>service.signer.max_ttl:raise HTTPException(422,"Invalid download lifetime")
        try:
            url=service.issue(data.object,actor=actor,subject=sync_call(subject_for,actor),authorize=authorize,filename=data.filename,ttl=data.ttl)
        except (ValueError,PermissionError,FileNotFoundError,UnicodeError):
            raise HTTPException(404,"Not found") from None
        return {"url":url,"expires_in":data.ttl}
    batch_path=_path(issue_path.rstrip("/")+"/batch")
    if batch_path==service.path:raise ValueError("Separate batch path required")
    @router.post(batch_path,status_code=201)
    def batch(data:BatchDownload,response:Response,actor=Depends(current_user)):
        response.headers["Cache-Control"]="private, no-store"
        response.headers["Referrer-Policy"]="no-referrer"
        if actor is None:raise HTTPException(404,"Not found")
        if data.ttl>service.signer.max_ttl or len({entry.object for entry in data.entries})!=len(data.entries):
            raise HTTPException(422,"Invalid download batch")
        try:rows=service.issue_many([(entry.object,entry.filename) for entry in data.entries],actor=actor,
            subject=sync_call(subject_for,actor),authorize=authorize,ttl=data.ttl,max_total=max_batch_bytes)
        except (ValueError,PermissionError,FileNotFoundError,UnicodeError):
            raise HTTPException(404,"Not found") from None
        return {"data":rows,"total_bytes":sum(row["bytes"] for row in rows),"expires_in":data.ttl}
    router.add_api_route(service.path,service.dependency(current_user,subject_for,authorize),methods=["GET"])
    return router
