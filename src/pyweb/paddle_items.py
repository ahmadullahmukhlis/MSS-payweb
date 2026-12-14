"""Explicit subscription item replacement with nonmutating preview."""
from .cashier_paddle import PaddleBilling,_id
MODES=frozenset(("prorated_immediately","prorated_next_billing_period","full_immediately","full_next_billing_period","do_not_bill"))
class SubscriptionItems(PaddleBilling):
    def __init__(self,*args,authorize,**kwargs):
        super().__init__(*args,**kwargs)
        if not callable(authorize):raise TypeError("Policy required")
        self.authorize=authorize
    def change_items(self,principal,customer,subscription,items,*,proration,preview=True):
        _id(customer,"ctm");_id(subscription,"sub")
        if type(preview) is not bool or proration not in MODES:raise ValueError("Invalid proration")
        if principal is None or self.authorize(principal,customer,"items:preview" if preview else "items:change") is not True:raise PermissionError("Access denied")
        if not isinstance(items,(tuple,list)) or not 1<=len(items)<=20:raise ValueError("Invalid items")
        payload=[];seen=set()
        for name,quantity in items:
            if name not in self.prices or self.prices[name] in seen or type(quantity) is not int or not 1<=quantity<=10000:raise ValueError("Invalid item")
            seen.add(self.prices[name]);payload.append({"price_id":self.prices[name],"quantity":quantity})
        current=self.subscription(customer,subscription)
        if current.get("status") not in ("active","trialing"):raise ValueError("Unsupported subscription status")
        row=self._call("PATCH","/subscriptions/"+subscription+("/preview" if preview else ""),json={"items":payload,"proration_billing_mode":proration})
        if row.get("id")!=subscription or row.get("customer_id")!=customer:raise ValueError("Unexpected subscription")
        def totals(key):
            value=row.get(key)
            if value is None:return None
            if not isinstance(value,dict):raise ValueError("Invalid preview")
            details=value.get("details",{}).get("totals",{})
            return {k:v for k,v in details.items() if k in ("total","subtotal","tax","currency_code") and isinstance(v,str)}
        return {"id":subscription,"status":row.get("status"),"preview":preview,"immediate":totals("immediate_transaction"),"next":totals("next_transaction")}
