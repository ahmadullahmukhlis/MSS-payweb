"""Validate an already trusted FX quote before exact minor-unit conversion."""
from dataclasses import dataclass
import re
from .billing_currency_conversion_quote import convert_minor

@dataclass(frozen=True)
class FXQuote:
    source: str
    target: str
    rate: str
    issued: int
    expires: int
    source_digits: int=2
    target_digits: int=2

def convert_quote(quote,amount,*,source,target,now,max_lifetime=300,max_age=None,max_target_minor=None):
    if not isinstance(quote,FXQuote) or any(not isinstance(c,str) or not re.fullmatch(r"[A-Z]{3}",c) for c in (source,target,quote.source,quote.target)):
        raise ValueError("Invalid currency pair")
    if source!=quote.source or target!=quote.target or source==target:
        raise ValueError("Quote currency mismatch")
    if any(type(v) is not int for v in (quote.issued,quote.expires,now,max_lifetime)) or not 1<=max_lifetime<=86400 or not 0<=quote.issued<=now<quote.expires or not 1<=quote.expires-quote.issued<=max_lifetime:
        raise ValueError("Quote outside validity window")
    if max_age is not None and (type(max_age) is not int or not 0<=max_age<=86400):
        raise ValueError("Invalid quote age limit")
    if max_target_minor is not None and (type(max_target_minor) is not int or not 0<=max_target_minor<=10**30):
        raise ValueError("Invalid target amount limit")
    if max_age is not None and now-quote.issued>max_age:
        raise ValueError("Quote too old")
    result=convert_minor(amount,quote.rate,source_digits=quote.source_digits,target_digits=quote.target_digits)
    if max_target_minor is not None and abs(result)>max_target_minor:
        raise ValueError("Target amount exceeds ceiling")
    return result
