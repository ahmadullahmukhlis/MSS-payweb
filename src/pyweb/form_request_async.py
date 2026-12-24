"""Async form request lifecycle using shared checked JSON admission."""
from collections.abc import Mapping
from copy import deepcopy
from inspect import isawaitable,iscoroutinefunction
from types import MappingProxyType
from fastapi import HTTPException,Request,Depends
from starlette.concurrency import run_in_threadpool
from .form_request import FormRequest,form_rule_registry
from .validation import ValidationError
from .http_json_body_strict import strict_json_dependency,strict_json_object

PRIVATE={"Cache-Control":"no-store"}

async def _invoke(fn,*args):
    result=await fn(*args) if iscoroutinefunction(fn) else await run_in_threadpool(fn,*args)
    return await result if isawaitable(result) else result


class AsyncFormRequest(FormRequest):
    """Use async methods for async callbacks; inherited sync API stays strict."""
    def __init__(self,schema,*,authorize,prepare=None,rules=None,max_bytes=65536,
                 max_messages=10000,timeout=10,max_depth=64,max_nodes=100000):
        super().__init__(schema,authorize=authorize,prepare=prepare,max_bytes=max_bytes)
        self.rules=MappingProxyType({} if rules is None else form_rule_registry(rules))
        options=dict(max_bytes=max_bytes,max_messages=max_messages,timeout=timeout,
                     max_depth=max_depth,max_nodes=max_nodes)
        strict_json_dependency(**options)
        self.intake_options=MappingProxyType(options)

    async def authorize_async(self,user,request):
        try:
            allowed=await _invoke(self.authorizer,user,request)
        except HTTPException:
            raise
        except Exception:
            raise HTTPException(503,"Authorization unavailable",headers=PRIVATE) from None
        if allowed is not True:
            raise HTTPException(403,"Forbidden",headers=PRIVATE)

    async def prepare_async(self,data):
        if not isinstance(data,Mapping):
            raise ValidationError({"_payload":["Must be an object."]})
        snapshot=deepcopy(dict(data))
        if self.preparer is not None:
            snapshot=await _invoke(self.preparer,snapshot)
        if not isinstance(snapshot,Mapping):
            raise TypeError("Preparation must return a mapping")
        return deepcopy(dict(snapshot))

    async def validate_async(self,data):
        prepared=await self.prepare_async(data)
        values=await run_in_threadpool(self.validator.validate,prepared)
        errors={}
        for name,rule in self.rules.items():
            message=await _invoke(rule,deepcopy(dict(values)))
            if message is None:continue
            if not isinstance(message,str) or not 1<=len(message)<=500:
                raise TypeError("Rule must return a message or None")
            errors[name]=[message]
        if errors:raise ValidationError(errors)
        return values

    async def validation_result_async(self,data):
        try:return {"valid":True,"data":await self.validate_async(data),"errors":{}}
        except ValidationError as exc:
            return {"valid":False,"data":None,"errors":deepcopy(exc.errors)}

    async def validate_http_async(self,data):
        result=await self.validation_result_async(data)
        if not result["valid"]:
            raise HTTPException(422,{"message":"Validation failed","errors":result["errors"]},headers=PRIVATE)
        return result["data"]

    async def read(self,request):
        return await strict_json_object(request,**self.intake_options)

    async def resolve(self,user,request):
        await self.authorize_async(user,request)
        return await self.validate_http_async(await self.read(request))

    def action_dependency(self,current_user,action):
        if not callable(action):raise TypeError("Expected action")
        resolve=self.dependency(current_user)
        async def dependency(request:Request,user=Depends(current_user)):
            values=await resolve(request,user)
            return await _invoke(action,user,values)
        return dependency

    async def batch_results_async(self,rows,*,maximum=100):
        if type(maximum) is not int or not 1<=maximum<=1000 or not isinstance(rows,(list,tuple)) or len(rows)>maximum:
            raise ValueError("Invalid validation batch")
        return tuple([await self.validation_result_async(row) for row in rows])
