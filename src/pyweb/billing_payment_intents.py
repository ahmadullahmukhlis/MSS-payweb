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

def validate_expected_payment(identity,amount,currency):
    identifier(identity,"pi");positive(amount,99999999)
    if not isinstance(currency,str) or not re.fullmatch(r"[a-z]{3}",currency):raise ValueError("Invalid currency")
    return identity,amount,currency

def payment_snapshot(row):
    if not isinstance(row,dict) or row.get("status") not in PAYMENT_STATES:raise ValueError("Invalid payment state")
    identity,amount,currency=validate_expected_payment(row.get("id"),row.get("amount"),row.get("currency"))
    return {"id":identity,"amount":amount,"currency":currency,"status":row["status"]}

def payment_phase(status):
    if status not in PAYMENT_STATES:raise ValueError("Invalid payment state")
    return {"succeeded":"paid","canceled":"canceled","processing":"pending","requires_capture":"authorized","requires_action":"action_required","requires_confirmation":"confirmation_required","requires_payment_method":"method_required"}[status]

def payment_differences(row,identity,amount,currency):
    expected=dict(zip(("id","amount","currency"),validate_expected_payment(identity,amount,currency)))
    actual=payment_snapshot(row)
    return tuple(k for k,v in expected.items() if actual[k]!=v)

def payment_reconciliation(row,identity,amount,currency):
    actual=payment_snapshot(row);differences=payment_differences(actual,identity,amount,currency)
    return {**actual,"phase":payment_phase(actual["status"]),"differences":differences,"ready_for_review":not differences and actual["status"]=="succeeded"}

def require_reconciled_payment(row,identity,amount,currency):
    report=payment_reconciliation(row,identity,amount,currency)
    if not report["ready_for_review"]:raise ValueError("Payment not reconciled")
    return report

def retrieve_reconciled_payment(billing,principal,customer,identity,*,amount,currency):
    validate_expected_payment(identity,amount,currency);identifier(customer,"cus")
    result=billing.retrieve(principal,customer,identity,kind="payment",confirmation=False)
    return payment_reconciliation(result,identity,amount,currency)

def validate_payment_selection(entries):
    if not isinstance(entries,(list,tuple)) or not 1<=len(entries)<=50:raise ValueError("Invalid payment selection")
    entries=tuple(validate_expected_payment(*e) for e in entries)
    if len({e[0] for e in entries})!=len(entries):raise ValueError("Duplicate payment")
    return entries

def reconcile_payments(billing,principal,customer,entries):
    identifier(customer,"cus")
    return tuple(retrieve_reconciled_payment(billing,principal,customer,i,amount=a,currency=c) for i,a,c in validate_payment_selection(entries))

def payment_batch_report(reports):
    from collections import Counter
    rows=tuple(reports)
    return {"count":len(rows),"phases":dict(Counter(r["phase"] for r in rows)),"needs_review":tuple(r["id"] for r in rows if r["ready_for_review"] is not True)}
