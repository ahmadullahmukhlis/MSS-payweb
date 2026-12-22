"""Reusable FastAPI form-request contract with explicit authorization and body budgets."""
from collections.abc import Mapping
from copy import deepcopy
from fastapi import Request,HTTPException,Depends
from starlette.concurrency import run_in_threadpool
from .validation import Validator,ValidationError
from .nested_validation import NestedValidator
from .json_serialization import strict_loads

class FormRequest:
    def __init__(self,schema,*,authorize,prepare=None,max_bytes=65536):
        if not callable(authorize) or (prepare is not None and not callable(prepare)):
            raise TypeError('Expected authorization and optional preparation callbacks')
        if type(max_bytes) is not int or not 1<=max_bytes<=1048576: raise ValueError('Invalid body budget')
        self.validator=schema if isinstance(schema,(Validator,NestedValidator)) else Validator(schema,reject_unknown=True)
        self.authorizer=authorize
        self.preparer=prepare
        self.max_bytes=max_bytes

    def authorize(self,user,request):
        from .orm_tools import sync_call
        if sync_call(self.authorizer,user,request) is not True:
            raise HTTPException(403,'Forbidden',headers={'Cache-Control':'no-store'})

    def prepare(self,data):
        from .orm_tools import sync_call
        if not isinstance(data,Mapping): raise ValidationError({'_payload':['Must be an object.']})
        value=deepcopy(dict(data))
        if self.preparer is not None: value=sync_call(self.preparer,value)
        if not isinstance(value,Mapping): raise TypeError('Preparation must return a mapping')
        return value

    def validate(self,data):
        return self.validator.validate(self.prepare(data))

    def validate_http(self,data):
        try: return self.validate(data)
        except ValidationError as exc:
            raise HTTPException(422,detail={'message':str(exc),'errors':exc.errors},headers={'Cache-Control':'no-store'}) from None

    def errors(self,data):
        try: self.validate(data)
        except ValidationError as exc: return {key:list(messages) for key,messages in exc.errors.items()}
        return {}

    def passes(self,data):
        return not self.errors(data)

    def fails(self,data):
        return not self.passes(data)

    async def read(self,request):
        headers=request.headers.getlist('content-type')
        if len(headers)!=1 or headers[0].split(';',1)[0].strip().lower()!='application/json':
            raise HTTPException(415,'JSON body required')
        raw=bytearray()
        async for chunk in request.stream():
            if len(raw)+len(chunk)>self.max_bytes: raise HTTPException(413,'Body too large')
            raw.extend(chunk)
        try: return strict_loads(bytes(raw),max_bytes=self.max_bytes)
        except (ValueError,UnicodeError,RecursionError):
            raise HTTPException(400,'Invalid JSON') from None

    async def resolve(self,user,request):
        await run_in_threadpool(self.authorize,user,request)
        data=await self.read(request)
        return await run_in_threadpool(self.validate_http,data)

    def dependency(self,current_user):
        if not callable(current_user): raise TypeError('Expected current user dependency')
        async def validated(request:Request,user=Depends(current_user)):
            return await self.resolve(user,request)
        return validated

    def validated_input(self,data):
        from .request_input import RequestInput
        return RequestInput(self.validate(data))

    def validate_only(self,data,*keys):
        if any(not isinstance(k,str) for k in keys): raise TypeError('Expected field names')
        result=self.validate(data)
        return {k:result[k] for k in keys if k in result}

    def validate_except(self,data,*keys):
        if any(not isinstance(k,str) for k in keys): raise TypeError('Expected field names')
        return {k:v for k,v in self.validate(data).items() if k not in keys}

    def validation_result(self,data):
        try: return {'valid':True,'data':self.validate(data),'errors':{}}
        except ValidationError as exc: return {'valid':False,'data':None,'errors':deepcopy(exc.errors)}

    def validate_with(self,data,callback):
        from .orm_tools import sync_call
        if not callable(callback): raise TypeError('Expected callback')
        return sync_call(callback,self.validate(data))

    def validate_field(self,data,key):
        result=self.validate(data)
        if key not in result: raise KeyError(key)
        return result[key]

    def validate_or(self,data,fallback):
        try: return self.validate(data)
        except ValidationError: return deepcopy(fallback)

    def authorized_validation(self,user,request,data):
        self.authorize(user,request)
        return self.validate(data)

    def dependency_only(self,current_user,*keys):
        if any(not isinstance(k,str) for k in keys): raise TypeError('Expected field names')
        resolve=self.dependency(current_user)
        async def selected(request:Request,user=Depends(current_user)):
            result=await resolve(request,user)
            return {k:result[k] for k in keys if k in result}
        return selected

    def dependency_except(self,current_user,*keys):
        if any(not isinstance(k,str) for k in keys): raise TypeError('Expected field names')
        resolve=self.dependency(current_user)
        async def selected(request:Request,user=Depends(current_user)):
            result=await resolve(request,user)
            return {k:v for k,v in result.items() if k not in keys}
        return selected

def form_rule_registry(rules):
    if not isinstance(rules,dict) or not 1<=len(rules)<=100 or any(not isinstance(k,str) or not k or not callable(v) for k,v in rules.items()):raise ValueError("Invalid rule registry")
    return dict(rules)

def form_cross_errors(data,rules):
    from .orm_tools import sync_call
    if not isinstance(data,Mapping):raise TypeError("Expected validated mapping")
    errors={}
    for key,rule in form_rule_registry(rules).items():
        result=sync_call(rule,deepcopy(dict(data)))
        if result is None:continue
        if not isinstance(result,str) or not result or len(result)>500:raise TypeError("Rule must return an error message or None")
        errors[key]=[result]
    return errors

def form_cross_validate(form,data,rules):
    values=form.validate(data)
    errors=form_cross_errors(values,rules)
    if errors:raise ValidationError(errors)
    return values

def form_same_fields(left,right,message="Fields must match."):
    if not all(isinstance(v,str) and v for v in (left,right,message)):raise ValueError("Invalid field rule")
    return lambda data:None if left in data and right in data and data[left]==data[right] else message

def form_ordered_fields(first,last,message="Invalid field order."):
    if not all(isinstance(v,str) and v for v in (first,last,message)):raise ValueError("Invalid field rule")
    def check(data):
        try:return None if data[first]<=data[last] else message
        except (KeyError,TypeError):return message
    return check

def form_required_when(field,predicate,message="Field is required."):
    from .orm_tools import sync_call
    if not isinstance(field,str) or not field or not callable(predicate):raise ValueError("Invalid conditional field")
    def check(data):
        result=sync_call(predicate,deepcopy(data))
        if type(result) is not bool:raise TypeError("Predicate must return boolean")
        return message if result and (field not in data or data[field] is None or data[field]=="") else None
    return check

def form_cross_result(form,data,rules):
    try:return {"valid":True,"data":form_cross_validate(form,data,rules),"errors":{}}
    except ValidationError as exc:return {"valid":False,"data":None,"errors":deepcopy(exc.errors)}

def form_cross_dependency(form,current_user,rules):
    rules=form_rule_registry(rules)
    if not callable(current_user):raise TypeError("Expected current user")
    async def dependency(request:Request,user=Depends(current_user)):
        values=await form.resolve(user,request)
        errors=await run_in_threadpool(form_cross_errors,values,rules)
        if errors:raise HTTPException(422,detail={"message":"Validation failed","errors":errors},headers={"Cache-Control":"no-store"})
        return values
    return dependency

def form_authorized_action(form,user,request,data,action,*,rules):
    from .orm_tools import sync_call
    if not callable(action):raise TypeError("Expected action")
    form.authorize(user,request)
    return sync_call(action,user,form_cross_validate(form,data,rules))

def form_transaction_action(db,form,user,request,data,action,*,rules):
    from .orm_tools import sync_call
    if not callable(action):raise TypeError("Expected action")
    form.authorize(user,request)
    values=form_cross_validate(form,data,rules)
    with db.transaction() as session:return sync_call(action,session,user,values)


def form_operation_registry(contracts):
    if not isinstance(contracts,dict) or not 1<=len(contracts)<=100 or any(not isinstance(k,str) or not k or not isinstance(v,FormRequest) for k,v in contracts.items()):raise ValueError("Invalid form registry")
    return dict(contracts)

def form_operation_select(contracts,operation):
    return form_operation_registry(contracts)[operation]

def form_operation_validate(contracts,operation,data):
    return form_operation_select(contracts,operation).validate(data)

def form_operation_authorized(contracts,operation,user,request,data):
    return form_operation_select(contracts,operation).authorized_validation(user,request,data)

def form_operation_errors(contracts,operation,data):
    return form_operation_select(contracts,operation).errors(data)

async def form_operation_resolve(contracts,operation,user,request):
    return await form_operation_select(contracts,operation).resolve(user,request)

def form_operation_dependency(contracts,selector,current_user):
    from .orm_tools import sync_call
    rows=form_operation_registry(contracts)
    if not callable(selector) or not callable(current_user):raise TypeError("Expected callbacks")
    async def dependency(request:Request,user=Depends(current_user)):
        key=await run_in_threadpool(sync_call,selector,request)
        if key not in rows:raise HTTPException(400,"Unsupported operation")
        return await form_operation_resolve(rows,key,user,request)
    return dependency

def form_operation_batch(contracts,operations,user,request,*,maximum=100):
    if type(maximum) is not int or not 1<=maximum<=1000 or not isinstance(operations,(list,tuple)) or len(operations)>maximum:raise ValueError("Invalid batch")
    rows=form_operation_registry(contracts)
    return tuple(form_operation_authorized(rows,k,user,request,v) for k,v in operations)

def form_operation_report(contracts):
    return {k:{"max_bytes":v.max_bytes,"prepares":v.preparer is not None} for k,v in form_operation_registry(contracts).items()}

def form_operation_require(contracts,operations):
    rows=form_operation_registry(contracts)
    if not isinstance(operations,(tuple,list)) or not set(operations)<=rows.keys():raise ValueError("Missing operation")
    return {k:rows[k] for k in operations}
