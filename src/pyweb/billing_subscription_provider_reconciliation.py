import re
from .billing import Subscription
class SubscriptionReconciler:
    def __init__(self,db,checkout):self.db,self.checkout=db,checkout
    def inspect(self,identity,customer):
        if not isinstance(identity,str) or not re.fullmatch(r"sub_[A-Za-z0-9]{1,200}",identity):raise ValueError("Invalid subscription")
        with self.db.transaction() as s:
            local=s.get(Subscription,identity)
            if local is None or local.customer!=customer:raise LookupError("Subscription unavailable")
            status,event_time=local.status,local.event_time
        response=self.checkout.client.get("https://api.stripe.com/v1/subscriptions/"+identity,auth=(self.checkout.secret,""))
        response.raise_for_status()
        remote=response.json()
        if remote.get("id")!=identity or remote.get("customer")!=customer or not isinstance(remote.get("status"),str):raise ValueError("Provider identity mismatch")
        return {"id":identity,"local_status":status,"provider_status":remote["status"],"event_time":event_time,"matches":status==remote["status"]}
