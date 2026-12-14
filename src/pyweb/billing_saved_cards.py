"""Card summaries and off-session confirmation using customer-owned Stripe resources."""
import re
import httpx
from .billing_payment_intents import IntentBilling
from .billing_advanced import BillingError,identifier,positive,summary

class SavedCards(IntentBilling):
    @staticmethod
    def _card(row,customer,method):
        if row.get("id")!=method or row.get("customer")!=customer or row.get("type")!="card":
            raise PermissionError("Payment method ownership mismatch")
        card=row.get("card")
        if not isinstance(card,dict):raise BillingError("Invalid card response")
        brand,last4,month,year=(card.get(key) for key in ("brand","last4","exp_month","exp_year"))
        if (not isinstance(brand,str) or not re.fullmatch(r"[a-z0-9_-]{1,40}",brand) or
            not isinstance(last4,str) or not re.fullmatch(r"[0-9]{4}",last4) or
            type(month) is not int or not 1<=month<=12 or type(year) is not int or not 2000<=year<=9999):
            raise BillingError("Invalid card summary")
        return {"id":method,"brand":brand,"last4":last4,"exp_month":month,"exp_year":year}

    def card(self,principal,customer,method):
        self._permit(principal,customer,"card:read")
        row=self._owned("/payment_methods",method,"pm",customer)
        return self._card(row,customer,method)

    def cards(self,principal,customer,*,limit=20,after=None):
        self._permit(principal,customer,"card:list")
        positive(limit,100)
        params={"customer":customer,"type":"card","limit":limit}
        if after is not None:params["starting_after"]=identifier(after,"pm")
        page=self._call("GET","/payment_methods",params=params)
        rows,more=page.get("data"),page.get("has_more")
        if not isinstance(rows,list) or len(rows)>limit or type(more) is not bool or (more and not rows):
            raise BillingError("Invalid card page")
        result=[];seen=set()
        for row in rows:
            if not isinstance(row,dict):raise BillingError("Invalid card")
            method=identifier(row.get("id"),"pm")
            if method in seen or method==after:raise BillingError("Invalid pagination")
            seen.add(method);result.append(self._card(row,customer,method))
        return {"data":result,"next_after":result[-1]["id"] if more else None}

    def detach(self,principal,customer,method,*,request_id):
        self._permit(principal,customer,"card:detach")
        self._card(self._owned("/payment_methods",method,"pm",customer),customer,method)
        account=self._call("GET","/customers/"+customer)
        if account.get("id")!=customer or account.get("deleted") is True or not isinstance(account.get("invoice_settings"),dict):
            raise BillingError("Invalid customer response")
        if account["invoice_settings"].get("default_payment_method")==method:
            raise ValueError("Replace default payment method before detaching")
        result=self._call("POST","/payment_methods/"+method+"/detach",key=self._key(customer,"card:detach:"+method,request_id))
        if result.get("id")!=method or result.get("customer") is not None:
            raise BillingError("Detachment not confirmed")
        return {"id":method,"detached":True}

    def create_saved_payment(self,principal,customer,method,*,amount,currency,request_id):
        self._permit(principal,customer,"intent:off_session:create")
        positive(amount,99999999)
        if currency not in self.currencies:raise ValueError("Unsupported currency")
        self._card(self._owned("/payment_methods",method,"pm",customer),customer,method)
        data={"customer":customer,"payment_method":method,"payment_method_types[0]":"card",
            "amount":amount,"currency":currency,"confirmation_method":"automatic"}
        result=self._call("POST","/payment_intents",data=data,key=self._key(customer,"intent:off_session:create",request_id))
        if result.get("amount")!=amount or result.get("currency")!=currency or result.get("payment_method")!=method:
            raise BillingError("Unexpected saved payment")
        return self._view(result,customer,"payment")

    def confirm_off_session(self,principal,customer,payment,method,*,amount,currency,request_id):
        self._permit(principal,customer,"intent:off_session:confirm")
        positive(amount,99999999)
        if currency not in self.currencies:raise ValueError("Unsupported currency")
        identifier(method,"pm")
        self._card(self._owned("/payment_methods",method,"pm",customer),customer,method)
        row=self._owned("/payment_intents",payment,"pi",customer)
        def checked(result):
            if (result.get("id")!=payment or result.get("amount")!=amount or result.get("currency")!=currency or
                result.get("payment_method")!=method or result.get("payment_method_types")!=["card"] or
                result.get("confirmation_method")!="automatic"):
                raise BillingError("Unexpected payment configuration")
            return self._view(result,customer,"payment")
        current=checked(row)
        if current["status"] in ("succeeded","processing","requires_action","requires_capture"):
            return current
        if current["status"]!="requires_confirmation":raise ValueError("Payment cannot be confirmed")
        # A Stripe 402 can indicate authentication_required. Re-read the existing intent
        # rather than trusting or exposing the response's embedded error/client secret.
        try:
            response=self.client.request("POST","https://api.stripe.com/v1/payment_intents/"+payment+"/confirm",
                data={"payment_method":method,"off_session":"true"},
                auth=(self.secret,""),headers={"Stripe-Version":self.api_version,
                    "Idempotency-Key":self._key(customer,"intent:off_session:confirm:"+payment,request_id)},
                follow_redirects=False)
            if response.status_code!=402:
                response.raise_for_status()
        except httpx.HTTPError:
            raise BillingError("Confirmation uncertain; reconcile provider state") from None
        result=self._owned("/payment_intents",payment,"pi",customer)
        return checked(result)
