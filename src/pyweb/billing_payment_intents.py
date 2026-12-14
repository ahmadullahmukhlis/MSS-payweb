"""Owner-authorized Stripe.js payment and setup intent primitives."""
import re
from .billing_advanced import StripeBilling,BillingError,identifier,positive,summary

PAYMENT_STATES=frozenset(("requires_payment_method","requires_confirmation","requires_action","processing","requires_capture","canceled","succeeded"))
SETUP_STATES=frozenset(("requires_payment_method","requires_confirmation","requires_action","processing","canceled","succeeded"))

class IntentBilling(StripeBilling):
    def __init__(self,*args,currencies=("usd",),**kwargs):
        super().__init__(*args,**kwargs)
        self.currencies=frozenset(currencies)
        if not self.currencies or any(not isinstance(c,str) or not re.fullmatch(r"[a-z]{3}",c) for c in self.currencies):raise ValueError("Invalid currency catalog")

    def _view(self,row,customer,kind,*,secret=False):
        prefix,states=("pi",PAYMENT_STATES) if kind=="payment" else ("seti",SETUP_STATES)
        ident=identifier(row.get("id"),prefix)
        if row.get("customer")!=customer or row.get("status") not in states:raise BillingError("Unexpected intent response")
        result=summary(row,("id","status","amount","currency") if kind=="payment" else ("id","status"))
        result["requires_action"]=row["status"]=="requires_action"
        if secret and row["status"] not in ("succeeded","canceled"):
            value=row.get("client_secret")
            if not isinstance(value,str) or not re.fullmatch(re.escape(ident)+r"_secret_[A-Za-z0-9_]{1,240}",value):
                raise BillingError("Invalid client secret")
            result["client_secret"]=value
        return result

    def create_payment(self,principal,customer,*,amount,currency,request_id):
        self._permit(principal,customer,"intent:payment:create")
        positive(amount,99999999)
        if currency not in self.currencies:raise ValueError("Unsupported currency")
        data={"customer":customer,"amount":amount,"currency":currency,
            "automatic_payment_methods[enabled]":"true"}
        row=self._call("POST","/payment_intents",data=data,key=self._key(customer,"intent:payment:create",request_id))
        if row.get("amount")!=amount or row.get("currency")!=currency:raise BillingError("Unexpected payment amount")
        return self._view(row,customer,"payment",secret=True)

    def create_setup(self,principal,customer,*,request_id):
        self._permit(principal,customer,"intent:setup:create")
        row=self._call("POST","/setup_intents",data={"customer":customer,"usage":"off_session",
            "automatic_payment_methods[enabled]":"true"},key=self._key(customer,"intent:setup:create",request_id))
        return self._view(row,customer,"setup",secret=True)

    def retrieve(self,principal,customer,identity,*,kind="payment",confirmation=False):
        if kind not in ("payment","setup") or type(confirmation) is not bool:raise ValueError("Invalid intent type")
        self._permit(principal,customer,"intent:"+kind+(":confirm" if confirmation else ":read"))
        path,prefix=("/payment_intents","pi") if kind=="payment" else ("/setup_intents","seti")
        row=self._owned(path,identity,prefix,customer)
        return self._view(row,customer,kind,secret=confirmation)

    def cancel_intent(self,principal,customer,identity,*,kind="payment",request_id):
        if kind not in ("payment","setup"):raise ValueError("Invalid intent type")
        action="intent:"+kind+":cancel"
        self._permit(principal,customer,action)
        path,prefix=("/payment_intents","pi") if kind=="payment" else ("/setup_intents","seti")
        row=self._owned(path,identity,prefix,customer)
        if row.get("status")=="canceled":return self._view(row,customer,kind)
        if row.get("status") not in ("requires_payment_method","requires_confirmation","requires_action","requires_capture"):
            raise ValueError("Intent not cancellable by this workflow")
        result=self._call("POST",path+"/"+identity+"/cancel",key=self._key(customer,action+":"+identity,request_id))
        if result.get("id")!=identity or result.get("status")!="canceled":raise BillingError("Cancellation not confirmed")
        return self._view(result,customer,kind)
