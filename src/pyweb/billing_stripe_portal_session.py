import re
from urllib.parse import urlsplit
from fastapi import APIRouter,Depends,HTTPException,Response
class BillingPortal:
    def __init__(self,checkout,return_url):
        parsed=urlsplit(return_url)
        if parsed.scheme!="https" or not parsed.hostname or parsed.username is not None or parsed.password is not None:raise ValueError("HTTPS return URL required")
        self.checkout,self.return_url=checkout,return_url
    def create(self,customer):
        if not isinstance(customer,str) or not re.fullmatch(r"cus_[A-Za-z0-9]{1,200}",customer):raise ValueError("Invalid customer")
        response=self.checkout.client.post("https://api.stripe.com/v1/billing_portal/sessions",auth=(self.checkout.secret,""),data={"customer":customer,"return_url":self.return_url})
        response.raise_for_status()
        result=response.json()
        url=result["url"]
        parsed=urlsplit(url)
        if parsed.scheme!="https" or parsed.hostname!="billing.stripe.com" or parsed.port not in (None,443) or parsed.username is not None or parsed.password is not None:raise ValueError("Unexpected portal origin")
        return {"url":url}
def portal_router(auth,portal,customer_for):
    router=APIRouter(prefix="/billing")
    @router.post("/portal")
    def create(response:Response,user=Depends(auth.current_user)):
        customer=customer_for(user)
        if not customer:raise HTTPException(404,"Billing customer unavailable")
        result=portal.create(customer)
        response.headers["Cache-Control"]="no-store"
        return result
    return router

def portal_return_url(url,allowed_hosts):
    from .billing_advanced import https_url
    url=https_url(url)
    if not isinstance(allowed_hosts,(tuple,list)) or not 1<=len(allowed_hosts)<=100 or any(not isinstance(h,str) or not h or h!=h.lower() for h in allowed_hosts):raise ValueError('Invalid return host policy')
    if urlsplit(url).hostname not in allowed_hosts:raise ValueError('Return origin denied')
    return url

def portal_configuration(value):
    if value is not None and (not isinstance(value,str) or not re.fullmatch(r'bpc_[A-Za-z0-9]{1,200}',value)):raise ValueError('Invalid portal configuration')
    return value

def portal_parameters(customer,return_url,*,allowed_hosts,configuration=None):
    from .billing_advanced import identifier
    row={'customer':identifier(customer,'cus'),'return_url':portal_return_url(return_url,allowed_hosts)}
    if configuration is not None:row['configuration']=portal_configuration(configuration)
    return row

def portal_response(row,customer):
    from .billing_advanced import identifier,https_url,BillingError
    if not isinstance(row,dict) or row.get('customer')!=customer:raise BillingError('Unexpected portal customer')
    return {'id':identifier(row.get('id'),'bps'),'url':https_url(row.get('url'),'billing.stripe.com')}

def portal_create_owned(billing,principal,customer,*,return_url,allowed_hosts,request_id,configuration=None):
    from .billing_advanced import StripeBilling
    if not isinstance(billing,StripeBilling):raise TypeError('StripeBilling required')
    params=portal_parameters(customer,return_url,allowed_hosts=allowed_hosts,configuration=configuration);billing._permit(principal,customer,'billing_portal');key=billing._key(customer,'billing_portal',request_id)
    return portal_response(billing._call('POST','/billing_portal/sessions',data=params,key=key),customer)

def portal_return_registry(routes,allowed_hosts):
    if not isinstance(routes,dict) or not 1<=len(routes)<=100 or any(not isinstance(k,str) or not re.fullmatch(r'[a-z][a-z0-9_-]{0,63}',k) for k in routes):raise ValueError('Invalid return registry')
    return {k:portal_return_url(v,allowed_hosts) for k,v in routes.items()}

def portal_route_target(routes,name,allowed_hosts):
    rows=portal_return_registry(routes,allowed_hosts)
    if name not in rows:raise ValueError('Unknown return route')
    return rows[name]

def portal_create_route(billing,principal,customer,*,routes,route,allowed_hosts,request_id,configuration=None):
    url=portal_route_target(routes,route,allowed_hosts)
    return portal_create_owned(billing,principal,customer,return_url=url,allowed_hosts=allowed_hosts,request_id=request_id,configuration=configuration)

def portal_public_response(result):
    from .billing_advanced import https_url
    from starlette.responses import JSONResponse
    if not isinstance(result,dict) or 'url' not in result:raise ValueError('Invalid portal response')
    return JSONResponse({'url':https_url(result['url'],'billing.stripe.com')},headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff'})

def owned_portal_router(billing,current_user,customer_for,*,routes,allowed_hosts,configuration=None):
    from pydantic import BaseModel,ConfigDict,Field
    from .orm_tools import sync_call
    from .billing_advanced import BillingError
    if not callable(current_user) or not callable(customer_for):raise TypeError('Authentication and customer mapping required')
    allowed_hosts=tuple(allowed_hosts);routes=portal_return_registry(routes,allowed_hosts);portal_configuration(configuration)
    class Input(BaseModel):
        model_config=ConfigDict(extra='forbid',strict=True)
        route:str=Field(min_length=1,max_length=64)
        request_id:str=Field(min_length=1,max_length=128)
    router=APIRouter(prefix='/billing')
    @router.post('/portal/owned')
    def create(data:Input,user=Depends(current_user)):
        if user is None:raise HTTPException(401,'Authentication required')
        customer=sync_call(customer_for,user)
        if not customer:raise HTTPException(404,'Billing customer unavailable')
        try:result=portal_create_route(billing,user,customer,routes=routes,route=data.route,allowed_hosts=allowed_hosts,request_id=data.request_id,configuration=configuration)
        except ValueError:raise HTTPException(422,'Invalid portal request') from None
        except PermissionError:raise HTTPException(403,'Billing access denied') from None
        except BillingError:raise HTTPException(502,'Billing service unavailable') from None
        return portal_public_response(result)
    return router
