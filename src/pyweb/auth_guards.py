"""Explicit authentication selection, with no fallback after invalid credentials."""
from dataclasses import dataclass
from typing import Protocol,Mapping,Any
from types import MappingProxyType
import re,time
from fastapi import Request,HTTPException
from .security import digest
from .auth import User,Token

@dataclass(frozen=True)
class Principal:
    id:int|str
    attributes:Mapping[str,Any]
    def __post_init__(self):
        if type(self.id) not in (int,str) or self.id=="":raise ValueError("Invalid identity")
        object.__setattr__(self,"attributes",MappingProxyType(dict(self.attributes)))
    def public(self):return {**self.attributes,"id":self.id}

class UserProvider(Protocol):
    def retrieve(self,session,identity)->Principal|None:...

class DatabaseUserProvider:
    def retrieve(self,session,identity):
        row=session.get(User,identity)
        return Principal(row.id,{"email":row.email}) if row else None

class Guard(Protocol):
    def resolve(self,request:Request)->Principal|None:...

class TokenGuard:
    def __init__(self,db,provider=None):
        self.db=db;self.provider=DatabaseUserProvider() if provider is None else provider
        if not callable(getattr(self.provider,"retrieve",None)):raise TypeError("Invalid user provider")
    def resolve(self,request):
        headers=request.headers.getlist("authorization")
        if not headers:return None
        challenge={"WWW-Authenticate":"Bearer","Cache-Control":"no-store"}
        if len(headers)!=1:raise HTTPException(401,"Invalid bearer credentials",headers=challenge)
        match=re.fullmatch(r"Bearer ([A-Za-z0-9_-]{43})",headers[0],re.I)
        if not match:raise HTTPException(401,"Invalid bearer credentials",headers=challenge)
        with self.db.transaction() as session:
            token=session.get(Token,digest(match[1]))
            if not token or token.expires<=time.time():raise HTTPException(401,"Invalid or expired token",headers=challenge)
            from .orm_tools import sync_call
            principal=sync_call(self.provider.retrieve,session,token.user_id)
            if principal is not None and not isinstance(principal,Principal):raise TypeError("Invalid provider principal")
            if principal is None:raise HTTPException(401,"Invalid identity",headers=challenge)
            return principal

class SessionGuard:
    def __init__(self,sessions,provider=None):
        self.sessions=sessions;self.provider=DatabaseUserProvider() if provider is None else provider
        if not callable(getattr(self.provider,"retrieve",None)):raise TypeError("Invalid user provider")
    def resolve(self,request):
        parser=getattr(self.sessions,"request_token",None)
        if callable(parser):
            if parser(request) is None:return None
        elif self.sessions.cookie not in request.cookies:return None
        # Existing session service enforces expiry and CSRF on unsafe methods.
        identity=self.sessions.current(request)
        with self.sessions.db.transaction() as session:
            from .orm_tools import sync_call
            principal=sync_call(self.provider.retrieve,session,identity)
            if principal is not None and not isinstance(principal,Principal):raise TypeError("Invalid provider principal")
            if principal is None:raise HTTPException(401,"Invalid identity")
            return principal

class CallbackGuard:
    def __init__(self,callback):
        if not callable(callback):raise TypeError("Expected guard callback")
        self.callback=callback
    def resolve(self,request):
        from .orm_tools import sync_call
        result=sync_call(self.callback,request)
        if result is not None and not isinstance(result,Principal):raise TypeError("Guard must return Principal or None")
        return result

class AuthManager:
    def __init__(self,default="api"):
        if not isinstance(default,str) or not re.fullmatch(r"[a-z][a-z0-9_-]{0,63}",default):
            raise ValueError("Invalid default guard")
        self.default=default;self.guards={}
    def register(self,name,guard):
        if not isinstance(name,str) or not re.fullmatch(r"[a-z][a-z0-9_-]{0,63}",name) or name in self.guards:raise ValueError("Invalid or duplicate guard")
        if not callable(getattr(guard,"resolve",None)):raise TypeError("Invalid guard")
        self.guards[name]=guard
        return self
    def names(self):
        return tuple(self.guards)

    def has(self,name):
        return isinstance(name,str) and name in self.guards

    def guard(self,name=None):
        return self.guards[self.default if name is None else name]

    def set_default(self,name):
        if not self.has(name): raise KeyError(name)
        self.default=name
        return self

    def register_if_missing(self,name,guard):
        if not isinstance(name,str) or not re.fullmatch(r"[a-z][a-z0-9_-]{0,63}",name):
            raise ValueError("Invalid or duplicate guard")
        if not callable(getattr(guard,"resolve",None)):raise TypeError("Invalid guard")
        if self.has(name): return False
        self.register(name,guard)
        return True

    def unregister(self,name):
        if name==self.default: raise ValueError('Cannot remove default guard')
        return self.guards.pop(name,None) is not None

    def check(self,request,*names):
        return self.resolve(request,*names) is not None

    def is_guest(self,request,*names):
        return not self.check(request,*names)

    def identity(self,request,*names):
        principal=self.resolve(request,*names)
        return None if principal is None else principal.id

    def public_identity(self,request,*names):
        principal=self.resolve(request,*names)
        return None if principal is None else principal.public()

    def resolve(self,request,*names):
        from .orm_tools import sync_call
        selected=self.require_names(*names)
        for name in selected:
            principal=sync_call(self.guards[name].resolve,request)
            if principal is not None:
                if not isinstance(principal,Principal):raise TypeError("Invalid guard identity")
                return principal
        return None
    def require(self,*names):
        names=self.require_names(*names)
        def dependency(request:Request):
            user=self.resolve(request,*names)
            if user is None:raise HTTPException(401,"Authentication required")
            return user.public()
        return dependency
    def optional(self,*names):
        names=self.require_names(*names)
        def dependency(request:Request):
            user=self.resolve(request,*names)
            return user.public() if user is not None else None
        return dependency
    def guest(self,*names):
        selected=self.require_names(*names)
        def dependency(request:Request):
            if self.resolve(request,*selected) is not None:raise HTTPException(403,"Guest access required")
        return dependency

    def catalog(self):
        return {name:{'default':name==self.default,'guard':type(guard).__name__} for name,guard in self.guards.items()}

    def require_names(self,*names):
        selected=names or (self.default,)
        if len(selected)>64 or any(not self.has(n) for n in selected) or len(set(selected))!=len(selected): raise ValueError('Invalid guard selection')
        return tuple(selected)

    def resolve_checked(self,request,*names):
        return self.resolve(request,*self.require_names(*names))

    def require_principal(self,*names):
        selected=self.require_names(*names)
        def dependency(request:Request):
            principal=self.resolve_checked(request,*selected)
            if principal is None: raise HTTPException(401,'Authentication required')
            return principal
        return dependency

    def optional_principal(self,*names):
        selected=self.require_names(*names)
        def dependency(request:Request): return self.resolve_checked(request,*selected)
        return dependency

    def require_id(self,*names):
        required=self.require_principal(*names)
        def dependency(request:Request): return required(request).id
        return dependency

    def require_attribute(self,attribute,expected,*names):
        if not isinstance(attribute,str) or not attribute or attribute=='id': raise ValueError('Invalid principal attribute')
        from copy import deepcopy
        from .json_serialization import json_equal
        policy=deepcopy(expected)
        required=self.require_principal(*names)
        def dependency(request:Request):
            principal=required(request)
            value=principal.attributes.get(attribute)
            if attribute not in principal.attributes or not json_equal(value,policy): raise HTTPException(403,'Forbidden')
            return principal
        return dependency

    def authorize(self,predicate,*names):
        from .orm_tools import sync_call
        if not callable(predicate): raise TypeError('Expected authorization callback')
        required=self.require_principal(*names)
        def dependency(request:Request):
            principal=required(request)
            if sync_call(predicate,principal,request) is not True: raise HTTPException(403,'Forbidden')
            return principal
        return dependency

    def require_same_identity(self,*names):
        selected=self.require_names(*names)
        def dependency(request:Request):
            principals=[self.resolve_checked(request,n) for n in selected]
            if any(p is None for p in principals): raise HTTPException(401,'Authentication required')
            if any(type(p.id) is not type(principals[0].id) or p.id!=principals[0].id for p in principals): raise HTTPException(403,'Conflicting credentials')
            return principals[0]
        return dependency

    def require_agreement_fields(self,fields,*names):
        fields=principal_field_policy(fields)
        selected=self.require_names(*names)
        if len(selected)<2 or not fields:raise ValueError("Multiple guards and fields required")
        def dependency(request:Request):
            principals=[self.resolve_checked(request,name) for name in selected]
            if any(p is None for p in principals):raise HTTPException(401,"Authentication required")
            first=principals[0]
            from .json_serialization import json_equal
            for principal in principals:
                if type(principal.id) is not type(first.id) or principal.id!=first.id:raise HTTPException(403,"Conflicting credentials")
                if any(k not in principal.attributes or k not in first.attributes or not json_equal(principal.attributes[k],first.attributes[k]) for k in fields):
                    raise HTTPException(403,"Conflicting attributes")
            return principal_project(first,fields)
        return dependency

    def require_attributes(self,expected,*names):
        if not isinstance(expected,dict) or not 1<=len(expected)<=64:
            raise ValueError("Invalid attribute policy")
        fields=principal_field_policy(list(expected))
        # Scalar-only policy avoids ambiguous nested equality and mutable policy values.
        import math
        if any(type(v) not in (str,int,float,bool,type(None)) or (type(v) is float and not math.isfinite(v)) for v in expected.values()):
            raise ValueError("Expected scalar attribute values")
        policy=dict(expected)
        resolve=self.require_principal(*names)
        def dependency(request:Request):
            principal=resolve(request)
            for key in fields:
                if key not in principal.attributes:
                    raise HTTPException(403,"Forbidden")
                actual=principal.attributes[key]
                if type(actual) is not type(policy[key]) or actual!=policy[key]:
                    raise HTTPException(403,"Forbidden")
            return principal
        return dependency

    def require_exclusive(self,*names):
        """Require exactly one successful guard; invalid credentials never fall back."""
        selected=self.require_names(*names)
        if len(selected)<2:raise ValueError("Multiple guards required")
        def dependency(request:Request):
            matched=[]
            for name in selected:
                principal=self.resolve_checked(request,name)
                if principal is not None:matched.append(principal)
            if not matched:raise HTTPException(401,"Authentication required")
            if len(matched)!=1:raise HTTPException(403,"Multiple credentials supplied")
            return matched[0]
        return dependency

    def checked_guest(self,*names):
        selected=self.require_names(*names)
        def dependency(request:Request):
            if self.resolve_checked(request,*selected) is not None: raise HTTPException(403,'Guest access required')
        return dependency

def default_guards(auth):
    return AuthManager().register("api",TokenGuard(auth.db)).register("web",SessionGuard(auth.sessions))

def principal_field_policy(fields):
    if not isinstance(fields,(tuple,list)) or len(fields)>64 or any(not isinstance(k,str) or not k or k=="id" for k in fields) or len(set(fields))!=len(fields):raise ValueError("Invalid principal fields")
    return tuple(fields)

def principal_project(principal,fields):
    if not isinstance(principal,Principal):raise TypeError("Expected principal")
    return {"id":principal.id,**{k:principal.attributes[k] for k in principal_field_policy(fields) if k in principal.attributes}}

def principal_required_fields(principal,fields):
    fields=principal_field_policy(fields)
    row=principal_project(principal,fields)
    if not set(fields)<=row.keys():raise HTTPException(403,"Identity attributes unavailable")
    return row

def principal_field_dependency(manager,fields,*names):
    fields=principal_field_policy(fields);resolve=manager.require_principal(*names)
    def dependency(request:Request):return principal_project(resolve(request),fields)
    return dependency

def principal_checked_dependency(manager,fields,*names):
    fields=principal_field_policy(fields);resolve=manager.require_principal(*names)
    def dependency(request:Request):return principal_required_fields(resolve(request),fields)
    return dependency

def principal_policy_dependency(manager,fields,authorize,*names):
    from .orm_tools import sync_call
    if not callable(authorize):raise TypeError("Expected policy")
    resolve=manager.require_principal(*names);fields=principal_field_policy(fields)
    def dependency(request:Request):
        principal=resolve(request)
        if sync_call(authorize,principal,request) is not True:raise HTTPException(403,"Forbidden")
        return principal_project(principal,fields)
    return dependency

def principal_agreement(manager,request,*names):
    return manager.require_same_identity(*names)(request)

def principal_agreement_project(manager,request,fields,*names):
    return principal_project(principal_agreement(manager,request,*names),fields)

def principal_optional_project(manager,fields,*names):
    fields=principal_field_policy(fields);resolve=manager.optional_principal(*names)
    def dependency(request:Request):
        result=resolve(request)
        return None if result is None else principal_project(result,fields)
    return dependency

def principal_optional_checked(manager,fields,*names):
    fields=principal_field_policy(fields)
    resolve=manager.optional_principal(*names)
    def dependency(request:Request):
        principal=resolve(request)
        if principal is None:return None
        return principal_required_fields(principal,fields)
    return dependency

def principal_private_response(principal,fields):
    from starlette.responses import JSONResponse
    return JSONResponse(principal_project(principal,fields),headers={"Cache-Control":"no-store","Vary":"Authorization, Cookie"})


def principal_async_policy_dependency(manager,fields,authorize,*names):
    """Resolve a principal off the event loop and await authorization."""
    from inspect import isawaitable,iscoroutinefunction,iscoroutine,isgenerator,isasyncgen
    from starlette.concurrency import run_in_threadpool
    if not callable(authorize):raise TypeError("Expected policy")
    resolve=manager.require_principal(*names)
    fields=principal_field_policy(fields)
    async def dependency(request:Request):
        principal=await run_in_threadpool(resolve,request)
        if iscoroutinefunction(authorize):
            decision=await authorize(principal,request)
        else:
            decision=await run_in_threadpool(authorize,principal,request)
            if isawaitable(decision):decision=await decision
        if iscoroutine(decision):decision.close()
        elif isasyncgen(decision):await decision.aclose()
        elif isgenerator(decision):decision.close()
        if decision is not True:
            raise HTTPException(403,"Forbidden",headers={"Cache-Control":"no-store"})
        return principal_project(principal,fields)
    return dependency
