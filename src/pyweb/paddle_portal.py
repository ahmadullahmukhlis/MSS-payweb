"""Customer-authorized hosted billing portal."""
from urllib.parse import urlsplit
from .cashier_paddle import PaddleBilling,_id
def portal_url(value):
    if not isinstance(value,str) or len(value)>4096 or any(ord(c)<=32 or c=="\\" for c in value):raise ValueError("Invalid portal URL")
    p=urlsplit(value)
    if p.scheme!="https" or p.hostname not in ("customer-portal.paddle.com","sandbox-customer-portal.paddle.com","buyer-portal.paddle.com","sandbox-buyer-portal.paddle.com") or p.username or p.password or p.port not in (None,443) or p.fragment:
        raise ValueError("Untrusted portal URL")
    return value
class Portal(PaddleBilling):
    def __init__(self,*args,authorize,**kwargs):
        super().__init__(*args,**kwargs)
        if not callable(authorize):raise TypeError("Policy required")
        self.authorize=authorize
    def create(self,principal,customer,subscriptions=()):
        _id(customer,"ctm")
        if principal is None or self.authorize(principal,customer,"portal") is not True:raise PermissionError("Portal denied")
        if not isinstance(subscriptions,(list,tuple)) or len(subscriptions)>25 or len(set(subscriptions))!=len(subscriptions):raise ValueError("Invalid subscriptions")
        for sub in subscriptions:self.subscription(customer,_id(sub,"sub"))
        row=self._call("POST","/customers/"+customer+"/portal-sessions",json={"subscription_ids":list(subscriptions)})
        if row.get("customer_id")!=customer:raise ValueError("Unexpected portal owner")
        urls=row.get("urls",{}).get("general",{})
        return {"id":_id(row.get("id"),"cpls"),"url":portal_url(urls.get("overview"))}
