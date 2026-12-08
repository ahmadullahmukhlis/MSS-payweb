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
