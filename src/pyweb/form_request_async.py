"""Async form request lifecycle using shared checked JSON admission."""
import asyncio
import math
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
                 max_messages=10000,timeout=10,max_depth=64,max_nodes=100000,callback_timeout=30):
        if type(callback_timeout) not in (int,float) or not math.isfinite(callback_timeout) or not 0<callback_timeout<=300:
            raise ValueError('Invalid callback timeout')
        self.callback_timeout=callback_timeout
        super().__init__(schema,authorize=authorize,prepare=prepare,max_bytes=max_bytes)
        self.rules=MappingProxyType({} if rules is None else form_rule_registry(rules))
        options=dict(max_bytes=max_bytes,max_messages=max_messages,timeout=timeout,
                     max_depth=max_depth,max_nodes=max_nodes)
        strict_json_dependency(**options)
        self.intake_options=MappingProxyType(options)

    async def _bounded(self,fn,*args):
        timer=asyncio.timeout(self.callback_timeout)
        async with timer:result=await _invoke(fn,*args)
        if timer.expired():raise TimeoutError('Form callback expired')
        return result

    async def authorize_async(self,user,request):
        try:
            allowed=await self._bounded(self.authorizer,user,request)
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
            snapshot=await self._bounded(self.preparer,snapshot)
        if not isinstance(snapshot,Mapping):
            raise TypeError("Preparation must return a mapping")
        return deepcopy(dict(snapshot))

    async def validate_async(self,data):
        prepared=await self.prepare_async(data)
        values=await self._bounded(self.validator.validate,prepared)
        errors={}
        for name,rule in self.rules.items():
            message=await self._bounded(rule,deepcopy(dict(values)))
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
        data=await self.read(request)
        try:return await self.validate_http_async(data)
        except TimeoutError:raise HTTPException(503,'Validation unavailable',headers=PRIVATE) from None

    def action_dependency(self,current_user,action):
        if not callable(action):raise TypeError("Expected action")
        resolve=self.dependency(current_user)
        async def dependency(request:Request,user=Depends(current_user)):
            values=await resolve(request,user)
            return await self._bounded(action,user,values)
        return dependency

    async def batch_results_async(self,rows,*,maximum=100):
        if type(maximum) is not int or not 1<=maximum<=1000 or not isinstance(rows,(list,tuple)) or len(rows)>maximum:
            raise ValueError("Invalid validation batch")
        snapshots=deepcopy(tuple(rows))
        return tuple([await self.validation_result_async(row) for row in snapshots])

    @staticmethod
    def _keys(keys):
        if len(keys)>100 or any(not isinstance(k,str) or not k for k in keys) or len(set(keys))!=len(keys):
            raise ValueError("Invalid field selection")
        return keys

    async def validated_input_async(self,data):
        from .request_input import RequestInput
        return RequestInput(await self.validate_async(data))

    async def validate_only_async(self,data,*keys):
        self._keys(keys)
        values=await self.validate_async(data)
        return {k:values[k] for k in keys if k in values}

    async def validate_except_async(self,data,*keys):
        self._keys(keys)
        values=await self.validate_async(data)
        return {k:v for k,v in values.items() if k not in keys}

    async def validate_required_async(self,data,*keys):
        self._keys(keys)
        if not keys:raise ValueError("Required field selection is empty")
        values=await self.validate_async(data)
        missing={k:["Field is required."] for k in keys if k not in values}
        if missing:raise ValidationError(missing)
        return {k:values[k] for k in keys}

    async def validate_or_async(self,data,fallback):
        try:return await self.validate_async(data)
        except ValidationError:return deepcopy(fallback)

    async def validate_with_async(self,data,callback):
        if not callable(callback):raise TypeError("Expected callback")
        return await self._bounded(callback,await self.validate_async(data))

    async def validate_transform_async(self,data,transforms):
        if not isinstance(transforms,Mapping) or len(transforms)>100 or any(
                not isinstance(k,str) or not k or not callable(v) for k,v in transforms.items()):
            raise ValueError("Invalid field transforms")
        transforms=dict(transforms)
        values=await self.validate_async(data)
        if not transforms.keys()<=values.keys():raise KeyError("Unknown validated field")
        return {k:await self._bounded(transforms[k],deepcopy(v)) if k in transforms else v
                for k,v in values.items()}

    async def authorized_validation_async(self,user,request,data):
        await self.authorize_async(user,request)
        return await self.validate_async(data)

    async def batch_errors_async(self,rows,*,maximum=100):
        results=await self.batch_results_async(rows,maximum=maximum)
        return {i:r["errors"] for i,r in enumerate(results) if not r["valid"]}

    async def authorized_batch_async(self,user,request,rows,*,maximum=100):
        await self.authorize_async(user,request)
        if type(maximum) is not int or not 1<=maximum<=1000 or not isinstance(rows,(list,tuple)) or len(rows)>maximum:
            raise ValueError("Invalid validation batch")
        return tuple([await self.validate_async(row) for row in rows])

    async def batch_report_async(self,rows,*,maximum=100,concurrency=4,deadline=60,settled=False):
        """Bound concurrent independent validation; never dispatch write actions.

        Callbacks must be concurrency-safe. In settled mode ordinary provider
        failures become private error types; cancellation still propagates.
        """
        if type(maximum) is not int or not 1<=maximum<=1000 or not isinstance(rows,(tuple,list)) or len(rows)>maximum:
            raise ValueError("Invalid validation batch")
        if type(concurrency) is not int or not 1<=concurrency<=32 or type(deadline) not in (int,float) or not math.isfinite(deadline) or not 0<deadline<=300 or type(settled) is not bool:
            raise ValueError("Invalid batch policy")
        snapshots=deepcopy(tuple(rows))
        semaphore=asyncio.Semaphore(concurrency)
        async def validate(row):
            async with semaphore:
                try:return await self.validation_result_async(row)
                except Exception as exc:
                    if not settled:raise
                    return {"valid":False,"data":None,"errors":{},"error_type":type(exc).__name__}
        timer=asyncio.timeout(deadline)
        async with timer:
            async with asyncio.TaskGroup() as group:
                tasks=[group.create_task(validate(row)) for row in snapshots]
        if timer.expired():raise TimeoutError("Validation batch expired")
        return tuple(task.result() for task in tasks)

    async def authorized_batch_report_async(self,user,request,rows,**options):
        await self.authorize_async(user,request)
        return await self.batch_report_async(rows,**options)
