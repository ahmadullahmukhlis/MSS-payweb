from fastapi import Depends,HTTPException

def require_tenant(current_user,membership,*,parameter="tenant_id"):
    from fastapi import Request
    if not callable(current_user) or not callable(membership):raise TypeError("Expected callbacks")
    def dependency(request:Request,user=Depends(current_user)):
        tenant=request.path_params.get(parameter)
        if user is None:raise HTTPException(401)
        if not isinstance(tenant,str) or not 1<=len(tenant)<=160 or membership(user,tenant) is not True:
            raise HTTPException(403,"Tenant access denied")
        return tenant
    return dependency

from fastapi import Request
from .orm_tools import sync_call

def tenant_parameter(value):
    if not isinstance(value,str) or not value.isidentifier() or len(value)>80: raise ValueError("Invalid tenant parameter")
    return value

def tenant_identifier(value):
    if not isinstance(value,str) or not 1<=len(value)<=160 or any(ord(c)<33 or ord(c)==127 for c in value): raise ValueError("Invalid tenant identity")
    return value

def tenant_context(request,user,membership,*,parameter="tenant_id"):
    if user is None: raise HTTPException(401,"Authentication required",headers={"Cache-Control":"no-store"})
    if not callable(membership): raise TypeError("Membership required")
    try: tenant=tenant_identifier(request.path_params.get(tenant_parameter(parameter)))
    except ValueError: raise HTTPException(403,"Tenant access denied",headers={"Cache-Control":"no-store"}) from None
    if sync_call(membership,user,tenant) is not True: raise HTTPException(403,"Tenant access denied",headers={"Cache-Control":"no-store"})
    return {"tenant":tenant,"user":user}

def tenant_context_dependency(current_user,membership,*,parameter="tenant_id"):
    tenant_parameter(parameter)
    if not callable(current_user) or not callable(membership): raise TypeError("Expected callbacks")
    def dependency(request:Request,user=Depends(current_user)):
        return tenant_context(request,user,membership,parameter=parameter)
    return dependency

def tenant_permission_selection(permissions):
    import re
    if not isinstance(permissions,(list,tuple)) or not 1<=len(permissions)<=32 or any(not isinstance(v,str) or not re.fullmatch(r"[a-z][a-z0-9:_-]{0,79}",v) for v in permissions) or len(set(permissions))!=len(permissions): raise ValueError("Invalid permissions")
    return tuple(permissions)

def tenant_permission_context(context,permissions,authorize):
    permissions=tenant_permission_selection(permissions)
    if not isinstance(context,dict) or context.get("user") is None or not callable(authorize): raise HTTPException(403,"Tenant access denied")
    tenant=tenant_identifier(context.get("tenant"))
    if any(sync_call(authorize,context["user"],tenant,v) is not True for v in permissions): raise HTTPException(403,"Tenant access denied",headers={"Cache-Control":"no-store"})
    return context

def tenant_permission_dependency(resolve_context,permissions,authorize):
    permissions=tenant_permission_selection(permissions)
    if not callable(resolve_context) or not callable(authorize): raise TypeError("Expected callbacks")
    def dependency(context=Depends(resolve_context)):
        return tenant_permission_context(context,permissions,authorize)
    return dependency

def tenant_membership_all(*policies):
    if not 1<=len(policies)<=16 or any(not callable(p) for p in policies): raise ValueError("Invalid policies")
    return lambda user,tenant:all(sync_call(p,user,tenant) is True for p in policies)

def tenant_membership_any(*policies):
    if not 1<=len(policies)<=16 or any(not callable(p) for p in policies): raise ValueError("Invalid policies")
    return lambda user,tenant:any(sync_call(p,user,tenant) is True for p in policies)

def tenant_async_dependency(current_user,membership,*,parameter="tenant_id"):
    from inspect import isawaitable
    tenant_parameter(parameter)
    if not callable(current_user) or not callable(membership): raise TypeError("Expected callbacks")
    async def dependency(request:Request,user=Depends(current_user)):
        if user is None: raise HTTPException(401,"Authentication required",headers={"Cache-Control":"no-store"})
        try: tenant=tenant_identifier(request.path_params.get(parameter))
        except ValueError: raise HTTPException(403,"Tenant access denied",headers={"Cache-Control":"no-store"}) from None
        result=membership(user,tenant)
        if isawaitable(result): result=await result
        if result is not True: raise HTTPException(403,"Tenant access denied",headers={"Cache-Control":"no-store"})
        return {"tenant":tenant,"user":user}
    return dependency
