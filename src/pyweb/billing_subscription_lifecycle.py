"""Authorized subscription cancellation workflows using the pinned Stripe API."""
import time
from .billing_advanced import StripeBilling,BillingError,summary

class SubscriptionLifecycle(StripeBilling):
    FIELDS=("id","status","cancel_at_period_end","current_period_end","canceled_at","ended_at")
    def _result(self,row,customer,subscription):
        if row.get("id")!=subscription or row.get("customer")!=customer:
            raise BillingError("Unexpected subscription response")
        return summary(row,self.FIELDS)

    def cancel(self,principal,customer,subscription,*,request_id):
        self._permit(principal,customer,"subscription:cancel")
        key=self._key(customer,"subscription:cancel:"+subscription,request_id)
        current=self._owned("/subscriptions",subscription,"sub",customer)
        if current.get("status")=="canceled" or current.get("cancel_at_period_end") is True:
            return self._result(current,customer,subscription)
        if current.get("status") not in ("active","trialing","past_due"):
            raise ValueError("Unsupported subscription cancellation state")
        row=self._call("POST","/subscriptions/"+subscription,data={"cancel_at_period_end":"true"},key=key)
        if row.get("cancel_at_period_end") is not True:raise BillingError("Cancellation was not scheduled")
        return self._result(row,customer,subscription)

    def resume(self,principal,customer,subscription,*,request_id):
        self._permit(principal,customer,"subscription:resume")
        key=self._key(customer,"subscription:resume:"+subscription,request_id)
        current=self._owned("/subscriptions",subscription,"sub",customer)
        if current.get("status") not in ("active","trialing","past_due"):
            raise ValueError("Subscription cannot resume")
        if current.get("cancel_at_period_end") is False:
            if current.get("cancel_at") is not None:raise ValueError("Custom cancellation date requires separate policy")
            return self._result(current,customer,subscription)
        end=current.get("current_period_end")
        if current.get("cancel_at_period_end") is not True or type(end) is not int or end<=time.time():
            raise ValueError("Cancellation grace period ended")
        row=self._call("POST","/subscriptions/"+subscription,data={"cancel_at_period_end":"false"},key=key)
        if row.get("cancel_at_period_end") is not False:raise BillingError("Subscription remains scheduled for cancellation")
        return self._result(row,customer,subscription)

    def cancel_now(self,principal,customer,subscription,*,invoice_now=False,prorate=False):
        if type(invoice_now) is not bool or type(prorate) is not bool:raise ValueError("Explicit boolean cancellation options required")
        action="subscription:cancel_now_and_invoice" if invoice_now else "subscription:cancel_now"
        self._permit(principal,customer,action)
        current=self._owned("/subscriptions",subscription,"sub",customer)
        if current.get("status")=="canceled":return self._result(current,customer,subscription)
        if current.get("status") not in ("active","trialing","past_due","unpaid","paused","incomplete"):
            raise ValueError("Unsupported cancellation state")
        # Stripe ignores idempotency keys on DELETE. Reconcile uncertain results before retry.
        row=self._call("DELETE","/subscriptions/"+subscription,params={"invoice_now":str(invoice_now).lower(),"prorate":str(prorate).lower()})
        if row.get("status")!="canceled":raise BillingError("Immediate cancellation not confirmed")
        return self._result(row,customer,subscription)
