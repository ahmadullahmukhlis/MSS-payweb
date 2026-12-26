"""Explicit multi-field remote selection contracts for form submissions."""
import asyncio
import math
import re
from dataclasses import dataclass
from types import MappingProxyType
from fastapi import Depends,HTTPException,Request
from .remote_select_options import RemoteSelect,_id,_PRIVATE
from .http_json_body_strict import strict_json_fields,validate_json_limit

@dataclass(frozen=True)
class SelectionField:
    service:RemoteSelect
    minimum:int=0
    maximum:int|None=None
    allow_disabled:bool=False
    required:bool=True

    def __post_init__(self):
        if not isinstance(self.service,RemoteSelect):raise TypeError("Expected option service")
        maximum=self.service.max_selected if self.maximum is None else self.maximum
        if type(self.minimum) is not int or type(maximum) is not int or not 0<=self.minimum<=maximum<=self.service.max_selected or type(self.allow_disabled) is not bool or type(self.required) is not bool:
            raise ValueError("Invalid selection field policy")
        object.__setattr__(self,"maximum",maximum)

class RemoteSelectionForm:
    """All authorization is checked before any hydration.

    No database mutation is performed; recheck relevant invariants in the
    application's write transaction if availability can change concurrently.
    """
    def __init__(self,fields,*,maximum_ids=500,timeout=30):
        if not isinstance(fields,dict) or not 1<=len(fields)<=32 or any(not isinstance(k,str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,63}",k) or not isinstance(v,SelectionField) for k,v in fields.items()):
            raise ValueError("Invalid selection fields")
        if type(maximum_ids) is not int or not 1<=maximum_ids<=2000 or type(timeout) not in (int,float) or not math.isfinite(timeout) or not 0<timeout<=120:
            raise ValueError("Invalid selection budget")
        self.fields=MappingProxyType(dict(fields))
        self.maximum_ids=maximum_ids;self.timeout=timeout

    def schema(self):
        return {k:{"required":v.required,"minimum":v.minimum,"maximum":v.maximum,
                   "allow_disabled":v.allow_disabled} for k,v in self.fields.items()}

    def _snapshot(self,payload):
        if not isinstance(payload,dict) or not payload.keys()<=self.fields.keys():raise ValueError("Unexpected selection fields")
        values={}
        for name,field in self.fields.items():
            if name not in payload:
                if field.required:raise ValueError("Missing selection field")
                continue
            ids=payload[name]
            if not isinstance(ids,(list,tuple)) or not field.minimum<=len(ids)<=field.maximum:raise ValueError("Invalid selection cardinality")
            ids=tuple(_id(v) for v in ids)
            if len(set(ids))!=len(ids):raise ValueError("Duplicate selection")
            values[name]=ids
        if sum(map(len,values.values()))>self.maximum_ids:raise ValueError("Selection budget exceeded")
        return values

    async def _allow_all(self,principal):
        for field in self.fields.values():
            await field.service._allow(principal)

    async def validate(self,principal,payload):
        values=self._snapshot(payload)
        timer=asyncio.timeout(self.timeout)
        async with timer:
            await self._allow_all(principal)
            result={}
            for name,ids in values.items():
                field=self.fields[name]
                selected=await field.service.validate_selection(principal,ids,minimum=field.minimum,
                    maximum=field.maximum,allow_disabled=field.allow_disabled)
                result[name]=list(selected)
        if timer.expired():raise TimeoutError("Selection validation expired")
        return result

    async def changes(self,principal,previous,current):
        if not isinstance(previous,dict) or not previous.keys()<=self.fields.keys():raise ValueError("Invalid previous selections")
        old={}
        for name,ids in previous.items():
            if not isinstance(ids,(tuple,list)) or len(ids)>self.fields[name].maximum:raise ValueError("Invalid previous selection")
            old[name]=tuple(_id(v) for v in ids)
            if len(set(old[name]))!=len(old[name]):raise ValueError("Duplicate previous selection")
        if sum(map(len,old.values()))>self.maximum_ids:raise ValueError("Selection budget exceeded")
        selected=await self.validate(principal,current)
        result={}
        for name,ids in selected.items():
            before=old.get(name,())
            result[name]={"selected":ids,"added":[v for v in ids if v not in before],
                          "removed":[v for v in before if v not in ids],
                          "retained":[v for v in ids if v in before]}
        return result

    def dependency(self,current_user,*,max_bytes=32768):
        if not callable(current_user):raise TypeError("Expected principal dependency")
        validate_json_limit(max_bytes)
        required=tuple(k for k,v in self.fields.items() if v.required)
        allowed=tuple(self.fields)
        async def resolve(request:Request,user=Depends(current_user)):
            if user is None:raise HTTPException(401,"Authentication required",headers=_PRIVATE)
            try:
                timer=asyncio.timeout(self.timeout)
                async with timer:await self._allow_all(user)
                if timer.expired():raise TimeoutError("Authorization expired")
                payload=await strict_json_fields(request,required=required,allowed=allowed,max_bytes=max_bytes)
                return await self.validate(user,payload)
            except PermissionError:raise HTTPException(403,"Option access denied",headers=_PRIVATE) from None
            except TimeoutError:raise HTTPException(503,"Options unavailable",headers=_PRIVATE) from None
            except (ValueError,TypeError):raise HTTPException(422,"Invalid or unavailable selection",headers=_PRIVATE) from None
        return resolve
