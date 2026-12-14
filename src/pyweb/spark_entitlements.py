"""Provider-verified SaaS feature decisions using existing billing authorization."""
import re
from .billing_advanced import StripeBilling,identifier,BillingError

class SaaSPlans:
    def __init__(self,billing,plans):
        if not isinstance(billing,StripeBilling):raise TypeError("StripeBilling required")
        self.billing=billing
        self.plans={}
        for price,capabilities in plans.items():
            identifier(price,"price")
            values=frozenset(capabilities)
            if not values or len(values)>100 or any(not isinstance(c,str) or not re.fullmatch(r"[a-z][a-z0-9:_-]{0,99}",c) for c in values):raise ValueError("Invalid capability catalog")
            self.plans[price]=values
        if not 1<=len(self.plans)<=100:raise ValueError("Invalid plan catalog")

    def capabilities(self,principal,customer,subscription):
        self.billing._permit(principal,customer,"subscription_entitlements")
        row=self.billing._owned("/subscriptions",subscription,"sub",customer)
        if row.get("status") not in ("active","trialing"):return frozenset()
        items=row.get("items")
        if not isinstance(items,dict) or items.get("has_more") is not False or not isinstance(items.get("data"),list) or len(items["data"])>20:
            raise BillingError("Incomplete subscription items")
        result=set()
        for item in items["data"]:
            if not isinstance(item,dict) or not isinstance(item.get("price"),dict):raise BillingError("Invalid price")
            price=identifier(item["price"].get("id"),"price")
            quantity=item.get("quantity")
            if type(quantity) is int and quantity>0:result.update(self.plans.get(price,()))
        return frozenset(result)

    def allows(self,principal,customer,subscription,capability):
        return capability in self.capabilities(principal,customer,subscription)
