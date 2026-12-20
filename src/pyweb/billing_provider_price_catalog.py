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
