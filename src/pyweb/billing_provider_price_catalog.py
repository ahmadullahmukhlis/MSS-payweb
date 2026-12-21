import re
class PriceCatalog:
    def __init__(self,checkout):self.checkout=checkout
    def inspect(self,plan):
        identity=self.checkout.prices[plan]
        if not isinstance(identity,str) or not re.fullmatch(r"price_[A-Za-z0-9]{1,200}",identity):raise ValueError("Invalid price")
        response=self.checkout.client.get("https://api.stripe.com/v1/prices/"+identity,auth=(self.checkout.secret,""))
        response.raise_for_status()
        row=response.json()
        if row.get("id")!=identity or row.get("active") is not True:raise ValueError("Inactive or unexpected price")
        amount=row.get("unit_amount")
        currency=row.get("currency")
        if type(amount) is not int or amount<0 or not isinstance(currency,str) or not re.fullmatch("[a-z]{3}",currency):raise ValueError("Unsupported price")
        recurring=row.get("recurring")
        return {"plan":plan,"currency":currency,"amount_minor":amount,"interval":recurring.get("interval") if isinstance(recurring,dict) else None}

    def plan_names(self):
        return tuple(sorted(self.checkout.prices))

    def has_plan(self,plan):
        return isinstance(plan,str) and plan in self.checkout.prices

    def price_identity(self,plan):
        value=self.checkout.prices[plan]
        if not isinstance(value,str) or not re.fullmatch(r"price_[A-Za-z0-9]{1,200}",value):raise ValueError("Invalid price")
        return value

    def plan_selection(self,plans):
        if not isinstance(plans,(tuple,list)) or len(plans)>20 or any(not isinstance(p,str) or not self.has_plan(p) for p in plans) or len(set(plans))!=len(plans):raise ValueError("Invalid plan selection")
        for plan in plans:self.price_identity(plan)
        return tuple(plans)

    def inspect_many(self,plans):
        return tuple(self.inspect(plan) for plan in self.plan_selection(plans))

    def currency_prices(self,plans,currency):
        if not isinstance(currency,str) or not re.fullmatch("[a-z]{3}",currency):raise ValueError("Invalid currency")
        return tuple(r for r in self.inspect_many(plans) if r["currency"]==currency)

    def recurring_prices(self,plans,interval):
        if interval not in ("day","week","month","year"):raise ValueError("Invalid interval")
        return tuple(r for r in self.inspect_many(plans) if r["interval"]==interval)

    def one_time_prices(self,plans):
        return tuple(r for r in self.inspect_many(plans) if r["interval"] is None)

    def require_price(self,plan,*,currency,amount_minor):
        if not isinstance(currency,str) or not re.fullmatch("[a-z]{3}",currency) or type(amount_minor) is not int or amount_minor<0:raise ValueError("Invalid expected price")
        value=self.inspect(plan)
        if value["currency"]!=currency or value["amount_minor"]!=amount_minor:raise ValueError("Unexpected catalog price")
        return value

    def catalog_report(self,plans):
        rows=self.inspect_many(plans)
        return {"count":len(rows),"currencies":tuple(sorted({r["currency"] for r in rows})),"prices":rows}

def catalog_expectations(catalog,expected):
    if not isinstance(expected,dict) or not 1<=len(expected)<=20:raise ValueError("Invalid price expectations")
    catalog.plan_selection(list(expected));result={}
    for plan,row in expected.items():
        if not isinstance(row,dict) or set(row)!={"currency","amount_minor","interval"} or not isinstance(row["currency"],str) or not re.fullmatch("[a-z]{3}",row["currency"]) or type(row["amount_minor"]) is not int or row["amount_minor"]<0 or row["interval"] not in (None,"day","week","month","year"):raise ValueError("Invalid price expectation")
        result[plan]=dict(row)
    return result

def catalog_snapshot(catalog,plans):
    return {row["plan"]:{k:row[k] for k in ("currency","amount_minor","interval")} for row in catalog.inspect_many(plans)}

def catalog_compare(expected,actual):
    return {"missing":tuple(k for k in expected if k not in actual),"unexpected":tuple(k for k in actual if k not in expected),"changed":{k:{"expected":expected[k],"actual":actual[k]} for k in expected.keys()&actual.keys() if expected[k]!=actual[k]}}

def catalog_gate(catalog,expected):
    expected=catalog_expectations(catalog,expected);actual=catalog_snapshot(catalog,list(expected));changes=catalog_compare(expected,actual)
    return {"ready":not any(changes.values()),"changes":changes,"prices":actual}

def catalog_require(catalog,expected):
    report=catalog_gate(catalog,expected)
    if not report["ready"]:raise RuntimeError("Provider price catalog mismatch")
    return report

def catalog_digest(snapshot):
    import hashlib,json
    return hashlib.sha256(json.dumps(snapshot,sort_keys=True,allow_nan=False,separators=(",",":")).encode()).hexdigest()

def catalog_require_digest(catalog,plans,expected):
    import hmac
    snapshot=catalog_snapshot(catalog,plans)
    if not isinstance(expected,str) or len(expected)!=64 or not hmac.compare_digest(catalog_digest(snapshot),expected):raise RuntimeError("Price catalog changed")
    return snapshot

def catalog_authorized_gate(catalog,expected,*,actor,authorize):
    from .orm_tools import sync_call
    expected=catalog_expectations(catalog,expected)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,plan) is not True for plan in expected):raise PermissionError("Catalog inspection denied")
    return catalog_gate(catalog,expected)

def catalog_release_check(catalog,expected,callback):
    from .orm_tools import sync_call
    if not callable(callback):raise TypeError("Expected release callback")
    return sync_call(callback,catalog_require(catalog,expected))

def catalog_public_prices(catalog,expected):
    report=catalog_require(catalog,expected)
    return tuple({"plan":plan,**row} for plan,row in report["prices"].items())
