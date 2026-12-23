"""Conditional JSON Patch writes on a local JSON document store.

All cooperating writers must use the same lock; this is not a distributed
transaction. Write paths authorize the entire addressed JSON subtree.
"""
import asyncio
from fastapi import Depends, HTTPException, Request
from starlette.responses import Response
from starlette.concurrency import run_in_threadpool

from .api_json_patch import authorized_json_patch, patch_document
from .storage_atomic_json_document import JsonDocuments, document_bytes
from .http_conditional_write_policy import require_if_match, etag_for_bytes
from .http_request_content_type_policy import content_type_from_request
from .http_request_size_limit import read_checked_body
from .http_json_body_strict import decode_strict_json
from .filesystem_object_key_policy import object_key
from .validation_json_pointer_contract import pointer_checked
from .orm_tools import sync_call

_PRIVATE={"Cache-Control":"private, no-store"}


class ConditionalJsonPatch:
    def __init__(self,documents,*,lock,readable,writable,max_operations=100):
        if not isinstance(documents,JsonDocuments) or not hasattr(lock,"__enter__"):
            raise TypeError("Expected JSON document store and shared lock")
        if type(max_operations) is not int or not 1<=max_operations<=1000:
            raise ValueError("Invalid patch operation budget")
        if type(documents.max_bytes) is not int or not 1<=documents.max_bytes<=16777216:
            raise ValueError("Invalid document budget")
        for paths in (readable,writable):
            if not isinstance(paths,(tuple,list)) or len(paths)>1000:
                raise ValueError("Invalid pointer policy")
            for path in paths:
                pointer_checked(path)
        self.documents,self.lock=documents,lock
        self.readable,self.writable=tuple(readable),tuple(writable)
        self.max_operations=max_operations

    def etag(self,value):
        return etag_for_bytes(document_bytes(value,maximum=self.documents.max_bytes))

    def apply(self,name,operations,if_match,*,actor,authorize_object,authorize_path):
        name=object_key(name)
        if actor is None or sync_call(authorize_object,actor,name) is not True:
            raise PermissionError("Patch denied")
        rows=patch_document(operations,maximum=self.max_operations,max_bytes=self.documents.max_bytes)
        with self.lock:
            current=self.documents.get(name)
            require_if_match(if_match,self.etag(current),allow_wildcard=False)
            result=authorized_json_patch(current,rows,actor=actor,
                 authorize=lambda a,mode,path:sync_call(authorize_path,a,name,mode,path),
                 readable=self.readable,writable=self.writable,maximum=self.max_operations,
                 max_bytes=self.documents.max_bytes)
            tag=self.etag(result)
            self.documents.put(name,result)
        return Response(status_code=204,headers={**_PRIVATE,"ETag":tag})

    def endpoint(self,current_user,name_for,authorize_object,authorize_path,
                 *,max_messages=1000,seconds=10):
        if not all(callable(v) for v in (current_user,name_for,authorize_object,authorize_path)):
            raise TypeError("Expected identity and authorization callbacks")
        if (type(max_messages) is not int or not 1<=max_messages<=100000
                or type(seconds) not in (int,float) or not 0<seconds<=120):
            raise ValueError("Invalid intake limits")
        async def endpoint(request:Request,actor=Depends(current_user)):
            if actor is None:
                raise HTTPException(404,"Not found",headers=_PRIVATE)
            try:
                name=object_key(await run_in_threadpool(sync_call,name_for,request,actor))
                if await run_in_threadpool(sync_call,authorize_object,actor,name) is not True:
                    raise PermissionError
            except (ValueError,PermissionError):
                raise HTTPException(404,"Not found",headers=_PRIVATE) from None
            try:
                media,params=content_type_from_request(request)
            except HTTPException:
                raise HTTPException(415,"Unsupported patch media",headers=_PRIVATE) from None
            if (media!="application/json-patch+json" or set(params)-{"charset"}
                    or params.get("charset","utf-8").lower()!="utf-8"
                    or request.headers.getlist("content-encoding") not in ([],["identity"])):
                raise HTTPException(415,"Unsupported patch media",headers=_PRIVATE)
            matches=request.headers.getlist("if-match")
            if len(matches)!=1:
                raise HTTPException(428 if not matches else 400,"Expected one If-Match",headers=_PRIVATE)
            try:
                async with asyncio.timeout(seconds):
                    raw=await read_checked_body(request.scope,request.receive,
                        max_bytes=self.documents.max_bytes,max_messages=max_messages)
                operations=decode_strict_json(raw,max_bytes=self.documents.max_bytes)
                operations=patch_document(operations,maximum=self.max_operations,
                                          max_bytes=self.documents.max_bytes)
            except TimeoutError:
                raise HTTPException(408,"Patch intake timed out",headers=_PRIVATE) from None
            except OverflowError:
                raise HTTPException(413,"Patch exceeds budget",headers=_PRIVATE) from None
            except (ValueError,UnicodeError,RecursionError):
                raise HTTPException(400,"Invalid patch document",headers=_PRIVATE) from None
            try:
                return await run_in_threadpool(self.apply,name,operations,matches[0],
                         actor=actor,authorize_object=authorize_object,authorize_path=authorize_path)
            except HTTPException as exc:
                raise HTTPException(exc.status_code,exc.detail,headers=_PRIVATE) from None
            except (PermissionError,FileNotFoundError):
                raise HTTPException(404,"Not found",headers=_PRIVATE) from None
            except (ValueError,KeyError,IndexError,TypeError):
                raise HTTPException(422,"Patch could not be applied",headers=_PRIVATE) from None
        return endpoint
