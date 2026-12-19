"""Compare a trusted price catalog read to a server-defined checkout contract."""
from dataclasses import dataclass
import re
from .billing_provider_price_catalog import PriceCatalog
@dataclass(frozen=True)
class PriceExpectation:
    currency:str
    amount_minor:int
    interval:str|None=None
def checked_price(catalog,plan,expectations):
    if not isinstance(catalog,PriceCatalog) or not isinstance(expectations,dict) or not 1<=len(expectations)<=100 or not isinstance(plan,str) or plan not in expectations:
        raise ValueError("Unknown price plan")
    rule=expectations[plan]
    if not isinstance(rule,PriceExpectation) or not isinstance(rule.currency,str) or not re.fullmatch(r"[a-z]{3}",rule.currency) or type(rule.amount_minor) is not int or not 0<=rule.amount_minor<=10**15 or rule.interval not in (None,"day","week","month","year"):
        raise ValueError("Invalid price expectation")
    actual=catalog.inspect(plan)
    if actual["plan"]!=plan or actual["currency"]!=rule.currency or actual["amount_minor"]!=rule.amount_minor or actual["interval"]!=rule.interval:
        raise ValueError("Price catalog mismatch")
    return actual
