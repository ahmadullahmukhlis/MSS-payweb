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

def item_selection(prices,items):
    if not isinstance(prices,dict) or not isinstance(items,(tuple,list)) or not 1<=len(items)<=20:raise ValueError('Invalid items')
    rows=[];seen=set()
    for row in items:
        if not isinstance(row,(tuple,list)) or len(row)!=2:raise ValueError('Invalid item')
        name,quantity=row
        if not isinstance(name,str) or name not in prices or prices[name] in seen or type(quantity) is not int or not 1<=quantity<=10000:raise ValueError('Invalid item')
        seen.add(prices[name]);rows.append((name,quantity))
    return tuple(rows)

def item_proration(mode):
    if mode not in MODES:raise ValueError('Invalid proration mode')
    return mode

def item_plan(prices,items,*,proration):
    return {'items':item_selection(prices,items),'proration':item_proration(proration)}

def item_provider_payload(prices,items,*,proration):
    plan=item_plan(prices,items,proration=proration)
    return {'items':[{'price_id':prices[name],'quantity':quantity} for name,quantity in plan['items']],'proration_billing_mode':plan['proration']}

def item_plan_digest(prices,items,*,proration):
    import hashlib,json
    return hashlib.sha256(json.dumps(item_provider_payload(prices,items,proration=proration),sort_keys=True,separators=(',',':')).encode()).hexdigest()

def item_plan_changes(prices,before,after):
    a,b=map(lambda v:dict(item_selection(prices,v)),(before,after))
    return {'added':tuple(sorted(b.keys()-a.keys())),'removed':tuple(sorted(a.keys()-b.keys())),'changed':{k:(a[k],b[k]) for k in a.keys()&b.keys() if a[k]!=b[k]}}

def item_quantity_budget(prices,items,maximum):
    if type(maximum) is not int or not 1<=maximum<=200000:raise ValueError('Invalid quantity budget')
    rows=item_selection(prices,items)
    if sum(v for _,v in rows)>maximum:raise ValueError('Quantity budget exceeded')
    return rows

def item_preview_plan(service,principal,customer,subscription,items,*,proration):
    if not isinstance(service,SubscriptionItems):raise TypeError('Subscription service required')
    rows=item_selection(service.prices,items);mode=item_proration(proration)
    return {'plan_digest':item_plan_digest(service.prices,rows,proration=mode),'preview':service.change_items(principal,customer,subscription,rows,proration=mode,preview=True)}

def item_confirmed_change(service,principal,customer,subscription,items,*,proration,expected):
    import hmac
    if not isinstance(service,SubscriptionItems):raise TypeError('Subscription service required')
    rows=item_selection(service.prices,items);mode=item_proration(proration)
    if not isinstance(expected,str) or not expected.isascii() or not hmac.compare_digest(item_plan_digest(service.prices,rows,proration=mode),expected):raise ValueError('Item plan changed')
    return service.change_items(principal,customer,subscription,rows,proration=mode,preview=False)

def item_plan_report(prices,items,*,proration):
    plan=item_plan(prices,items,proration=proration)
    return {'count':len(plan['items']),'quantity':sum(v for _,v in plan['items']),'proration':plan['proration'],'digest':item_plan_digest(prices,plan['items'],proration=proration)}
