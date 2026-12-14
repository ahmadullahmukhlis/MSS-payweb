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
