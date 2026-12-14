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
