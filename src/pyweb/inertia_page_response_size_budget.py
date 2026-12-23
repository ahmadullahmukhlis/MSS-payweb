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

def response_budget_ratio(response,max_bytes):
    return response_bytes(response)/validate_budget(max_bytes)

def budget_overage(response,max_bytes):
    return max(0,response_bytes(response)-validate_budget(max_bytes))

def response_budget_batch(responses,*,policies=None,default=1048576):
    if not isinstance(responses,dict) or not 1<=len(responses)<=100 or any(not isinstance(k,str) or not k for k in responses):raise ValueError('Invalid response inventory')
    rows=budget_policies({} if policies is None else policies);validate_budget(default)
    return {k:budget_report(v,component_budget(k,rows,default=default)) for k,v in responses.items()}

def require_response_budgets(responses,**options):
    rows=response_budget_batch(responses,**options)
    if any(not v['fits'] for v in rows.values()):raise ValueError('Response budget exceeded')
    return rows

def budget_policy_changes(before,after):
    a,b=budget_policies(before),budget_policies(after)
    return {'added':tuple(sorted(b.keys()-a.keys())),'removed':tuple(sorted(a.keys()-b.keys())),'changed':tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}

def budget_policy_tighten(policies,maximum):
    maximum=validate_budget(maximum)
    return {k:min(v,maximum) for k,v in budget_policies(policies).items()}

def response_size_changes(before,after):
    if not isinstance(before,dict) or not isinstance(after,dict) or before.keys()!=after.keys() or len(before)>100:raise ValueError('Component inventory mismatch')
    return {k:response_bytes(after[k])-response_bytes(before[k]) for k in before}

def require_response_growth(before,after,*,maximum_growth=0):
    if type(maximum_growth) is not int or maximum_growth<0:raise ValueError('Invalid growth budget')
    changes=response_size_changes(before,after)
    if any(v>maximum_growth for v in changes.values()):raise ValueError('Response growth exceeds budget')
    return changes

def budget_response_summary(responses,**options):
    rows=response_budget_batch(responses,**options)
    return {'components':len(rows),'bytes':sum(v['bytes'] for v in rows.values()),'over_budget':tuple(k for k,v in rows.items() if not v['fits']),'reports':rows}

def budget_near_limit(responses,*,threshold=.9,**options):
    import math
    if type(threshold) not in (float,int) or not math.isfinite(threshold) or not 0<threshold<=1:raise ValueError('Invalid threshold')
    return tuple(k for k,v in response_budget_batch(responses,**options).items() if v['bytes']/v['limit']>=threshold)
