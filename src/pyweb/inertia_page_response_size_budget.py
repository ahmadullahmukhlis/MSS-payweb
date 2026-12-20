from .inertia import Inertia,SAFE
from starlette.responses import Response
class BoundedInertia(Inertia):
    def __init__(self,*args,max_bytes=1048576,**kwargs):
        if type(max_bytes) is not int or not 1024<=max_bytes<=16777216:raise ValueError("Invalid response budget")
        super().__init__(*args,**kwargs)
        self.max_bytes=max_bytes
    def render(self,*args,**kwargs):
        response=super().render(*args,**kwargs)
        if len(response.body)>self.max_bytes:return Response(status_code=500,headers=SAFE)
        return response

def validate_budget(max_bytes):
    if type(max_bytes) is not int or not 1024<=max_bytes<=16777216:
        raise ValueError("Invalid response budget")
    return max_bytes

def response_bytes(response):
    if not isinstance(getattr(response,"body",None),bytes):
        raise TypeError("Buffered response required")
    return len(response.body)

def remaining_bytes(response,max_bytes):
    return max(0,validate_budget(max_bytes)-response_bytes(response))

def fits_budget(response,max_bytes):
    return response_bytes(response)<=validate_budget(max_bytes)

def budget_report(response,max_bytes):
    return {"bytes":response_bytes(response),"limit":validate_budget(max_bytes),"remaining":remaining_bytes(response,max_bytes),"fits":fits_budget(response,max_bytes)}

def require_budget(response,max_bytes):
    if not fits_budget(response,max_bytes):
        raise ValueError("Response exceeds budget")
    return response

def limit_response(response,max_bytes):
    return response if fits_budget(response,max_bytes) else Response(status_code=500,headers=SAFE)

def budget_policies(policies):
    if not isinstance(policies,dict) or len(policies)>100 or any(not isinstance(k,str) or not k for k in policies):
        raise ValueError("Invalid component budgets")
    return {k:validate_budget(v) for k,v in policies.items()}

def component_budget(component,policies,*,default=1048576):
    return budget_policies(policies).get(component,validate_budget(default))

class ComponentBoundedInertia(BoundedInertia):
    def __init__(self,*args,policies=None,**kwargs):
        self.policies=budget_policies({} if policies is None else policies)
        super().__init__(*args,**kwargs)
    def render(self,request,component,props=None,**kwargs):
        response=Inertia.render(self,request,component,props,**kwargs)
        return limit_response(response,component_budget(component,self.policies,default=self.max_bytes))
