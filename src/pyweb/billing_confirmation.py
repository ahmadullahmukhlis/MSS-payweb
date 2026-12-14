"""Existing-card authentication pages for Stripe PaymentIntents and SetupIntents."""
import re
from importlib.resources import files
from fastapi import APIRouter,Depends,HTTPException,Request
from fastapi.responses import HTMLResponse,JSONResponse,Response
from jinja2 import Environment,select_autoescape
from .billing_advanced import BillingError,identifier
from .billing_payment_intents import IntentBilling

SAFE={"Cache-Control":"no-store","Referrer-Policy":"no-referrer","X-Content-Type-Options":"nosniff",
      "Content-Security-Policy":"default-src 'none'; script-src 'self' https://js.stripe.com; connect-src 'self' https://api.stripe.com https://r.stripe.com https://m.stripe.network; frame-src https://js.stripe.com https://hooks.stripe.com; img-src 'self' https://*.stripe.com; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"}

def fail(status,message):
    return HTTPException(status,message,headers=SAFE)

def confirmation_router(auth,billing,*,publishable_key,customer_for,authorize_intent,limiter):
    if not isinstance(billing,IntentBilling) or not callable(customer_for) or not callable(authorize_intent):
        raise TypeError("IntentBilling and explicit customer/intent policy required")
    if not isinstance(publishable_key,str) or not re.fullmatch(r"pk_(?:test|live)_[A-Za-z0-9_]{8,240}",publishable_key):
        raise ValueError("Stripe publishable key required")
    if not callable(getattr(limiter,"allow",None)):raise TypeError("Rate limiter required")
    if billing.secret.startswith("sk_test_") and not publishable_key.startswith("pk_test_") or billing.secret.startswith("sk_live_") and not publishable_key.startswith("pk_live_"):
        raise ValueError("Stripe key modes differ")
    current_user=auth.guards.require("web")
    router=APIRouter(prefix="/billing")
    root=files("pyweb").joinpath("templates","billing_confirmation")
    template=Environment(autoescape=select_autoescape(default=True)).from_string(root.joinpath("confirm.html.tmpl").read_text(encoding="utf-8"))
    script=root.joinpath("confirm.mjs.tmpl").read_text(encoding="utf-8")
    def get_intent(user,kind,identity,*,secret=False):
        if kind not in ("payment","setup"):raise fail(404,"Confirmation unavailable")
        path,prefix=("/payment_intents","pi") if kind=="payment" else ("/setup_intents","seti")
        try:identifier(identity,prefix)
        except ValueError:raise fail(404,"Confirmation unavailable") from None
        if not limiter.allow("billing-confirm:"+str(user["id"])):raise fail(429,"Too many requests")
        customer=customer_for(user)
        if not customer or authorize_intent(user,kind,identity) is not True:raise fail(404,"Confirmation unavailable")
        try:
            billing._permit(user,customer,"intent:"+kind+(":confirm" if secret else ":read"))
            row=billing._owned(path,identity,prefix,customer)
            result=billing._view(row,customer,kind)
            if kind=="payment":
                if type(result.get("amount")) is not int or result["amount"]<=0 or result.get("currency") not in billing.currencies:
                    raise BillingError("Invalid payment summary")
            if row["status"]=="requires_action":
                action=row.get("next_action")
                # This page authenticates an existing card; redirect and collection flows are separate.
                if row.get("payment_method_types")!=["card"] or row.get("confirmation_method","automatic")!="automatic" or not isinstance(action,dict) or action.get("type")!="use_stripe_sdk":
                    raise fail(409,"Use the original payment flow")
                if secret:result=billing._view(row,customer,kind,secret=True)
            return result
        except PermissionError:raise fail(404,"Confirmation unavailable") from None
        except (BillingError,ValueError):raise fail(502,"Payment provider unavailable") from None

    @router.get("/confirm-client.mjs",include_in_schema=False)
    def client():return Response(script,media_type="text/javascript",headers=SAFE)

    @router.get("/confirm/{kind}/{identity}",include_in_schema=False)
    def page(kind:str,identity:str,user=Depends(current_user)):
        result=get_intent(user,kind,identity)
        return HTMLResponse(template.render(kind=kind,identity=identity,key=publishable_key,result=result),headers=SAFE)

    @router.get("/confirm/{kind}/{identity}/state",include_in_schema=False)
    def state(kind:str,identity:str,request:Request,user=Depends(current_user)):
        # Browser fetch is same-origin; never accept a cross-origin read of secrets.
        if request.headers.get("Sec-Fetch-Site") not in (None,"same-origin"):
            raise fail(403,"Same-origin request required")
        result=get_intent(user,kind,identity,secret=True)
        return JSONResponse(result,headers=SAFE)
    return router
