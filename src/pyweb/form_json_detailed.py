"""Opt-in, field-addressed errors for JSON composite form submissions."""
from copy import deepcopy
from fastapi import Depends, HTTPException, Request
from starlette.concurrency import run_in_threadpool
from .form_json_composite import JsonCompositeForm,_scalar
from .form_typed_fields import _MISSING
from .http_json_body_strict import strict_json_dependency,validate_decoded_json
from .orm_tools import sync_call
from .validation import ValidationError

_PRIVATE={"Cache-Control":"private, no-store"}

class DetailedJsonCompositeForm(JsonCompositeForm):
    """Return declared dotted paths, never raw values or unknown client keys.

    Rules execute only after successful field parsing. Parser exceptions
    representing invalid inputs are mapped to stable messages.
    """
    def __init__(self,contract,*,max_errors=100):
        super().__init__(contract)
        if type(max_errors) is not int or not 1<=max_errors<=1000:raise ValueError("Invalid error budget")
        self.max_errors=max_errors

    def decode(self,value):
        errors={}
        def error(path,message):
            if len(errors)<self.max_errors:errors.setdefault(path,[message])
        def path(prefix,key):return f"{prefix}.{key}" if prefix else key
        try:validate_decoded_json(value,max_depth=32,max_nodes=10000)
        except (ValueError,UnicodeError):
            raise ValidationError({"_payload":["Form complexity limit exceeded."]}) from None
        if not isinstance(value,dict) or not value.keys()<=(self.normal.keys()|self.groups.keys()):
            raise ValidationError({"_payload":["Unexpected form fields."]})
        total=0
        def count(n):
            nonlocal total
            total+=n
            if total>self.contract.maximum_pairs:raise OverflowError
        def scalar(raw,spec,name):
            try:return _scalar(raw,spec)
            except (ValueError,OverflowError,TypeError):
                error(name,"Invalid form value.")
                return _MISSING
        def parse(data,tree,prefix,consume):
            if not isinstance(data,dict):
                error(prefix or "_payload","Expected an object.")
                return {}
            if not data.keys()<=tree.keys():error(prefix or "_payload","Unexpected form fields.")
            result={}
            for key,spec in tree.items():
                if len(errors)>=self.max_errors:break
                name=path(prefix,key)
                if isinstance(spec,dict):
                    nested=parse(data.get(key,{}),spec,name,consume)
                    if key in data or nested:result[key]=nested
                    continue
                if key not in data:
                    if spec.required:error(name,"Field is required.")
                    elif spec.default is not _MISSING:result[key]=deepcopy(spec.default)
                    continue
                raw=data[key]
                if spec.multiple:
                    if not isinstance(raw,list) or len(raw)>spec.maximum or (spec.required and not raw):
                        error(name,"Invalid repeated field.")
                        continue
                    consume(max(1,len(raw)))
                    items=[scalar(v,spec,path(name,i)) for i,v in enumerate(raw)]
                    result[key]=[v for v in items if v is not _MISSING]
                else:
                    consume(1)
                    item=scalar(raw,spec,name)
                    if item is not _MISSING:result[key]=item
            return result
        try:
            result=parse({k:v for k,v in value.items() if k in self.normal},self.normal,"",count)
            total_rows=0
            for name,group in self.contract.repeaters.items():
                if len(errors)>=self.max_errors:break
                rows=value.get(name,[])
                if not isinstance(rows,list) or not group.minimum_rows<=len(rows)<=group.maximum_rows:
                    error(name,"Invalid repeater row count.")
                    continue
                total_rows+=len(rows)
                if total_rows>self.contract.maximum_rows:raise OverflowError
                parsed=[]
                for index,row in enumerate(rows):
                    if len(errors)>=self.max_errors:break
                    row_pairs=0
                    def row_count(n):
                        nonlocal row_pairs
                        row_pairs+=n
                        if row_pairs>group.max_pairs_per_row:raise OverflowError
                        count(n)
                    parsed.append(parse(row,self.groups[name],path(name,index),row_count))
                if group.unique_by is not None:
                    seen=set()
                    for index,row in enumerate(parsed):
                        keypath=group.paths[group.unique_by]
                        current=row
                        for part in keypath:
                            if not isinstance(current,dict) or part not in current:
                                current=_MISSING;break
                            current=current[part]
                        field=path(path(name,index),group.unique_by)
                        if current is _MISSING:error(field,"Unique field is required.")
                        else:
                            try:
                                if current in seen:error(field,"Duplicate value.")
                                seen.add(current)
                            except TypeError:error(field,"Invalid unique value.")
                result[name]=parsed
        except OverflowError:
            raise ValidationError({"_payload":["Form budget exceeded."]}) from None
        if errors:raise ValidationError(errors)
        for rule in self.contract.rules:
            if sync_call(rule,deepcopy(result)) is not True:
                raise ValidationError({"_payload":["Composite form rule failed."]})
        return result

    def result(self,value):
        try:return {"valid":True,"data":self.decode(value),"errors":{}}
        except ValidationError as exc:return {"valid":False,"data":None,"errors":deepcopy(exc.errors)}

    def dependency(self,current_user,authorize,**intake):
        if not callable(current_user) or not callable(authorize):raise TypeError("Explicit form policy required")
        read=strict_json_dependency(**intake)
        async def resolve(request:Request,user=Depends(current_user)):
            if user is None or await run_in_threadpool(sync_call,authorize,user,request) is not True:
                raise HTTPException(403,"Forbidden",headers=_PRIVATE)
            data=await read(request)
            result=await run_in_threadpool(self.result,data)
            if not result["valid"]:
                raise HTTPException(422,{"message":"Validation failed","errors":result["errors"]},headers=_PRIVATE)
            return result["data"]
        return resolve


    def async_policy_dependency(self,current_user,authorize,**intake):
        """Authorize before intake and preserve detailed validation errors."""
        from inspect import isawaitable,iscoroutinefunction
        if not callable(current_user) or not callable(authorize):
            raise TypeError("Explicit form policy required")
        read=strict_json_dependency(**intake)
        async def resolve(request:Request,user=Depends(current_user)):
            if user is None:raise HTTPException(403,"Forbidden",headers=_PRIVATE)
            if iscoroutinefunction(authorize):
                allowed=await authorize(user,request)
            else:
                allowed=await run_in_threadpool(authorize,user,request)
                if isawaitable(allowed):allowed=await allowed
            if allowed is not True:raise HTTPException(403,"Forbidden",headers=_PRIVATE)
            data=await read(request)
            result=await run_in_threadpool(self.result,data)
            if not result["valid"]:
                raise HTTPException(422,{"message":"Validation failed","errors":result["errors"]},headers=_PRIVATE)
            return result["data"]
        return resolve
