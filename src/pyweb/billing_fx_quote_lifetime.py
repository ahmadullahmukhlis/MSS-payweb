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

def convert_quote(quote,amount,*,source,target,now,max_lifetime=300):
    if not isinstance(quote,FXQuote) or any(not isinstance(c,str) or not re.fullmatch(r"[A-Z]{3}",c) for c in (source,target,quote.source,quote.target)):
        raise ValueError("Invalid currency pair")
    if source!=quote.source or target!=quote.target or source==target:
        raise ValueError("Quote currency mismatch")
    if any(type(v) is not int for v in (quote.issued,quote.expires,now,max_lifetime)) or not 1<=max_lifetime<=86400 or not 0<=quote.issued<=now<quote.expires or not 1<=quote.expires-quote.issued<=max_lifetime:
        raise ValueError("Quote outside validity window")
    return convert_minor(amount,quote.rate,source_digits=quote.source_digits,target_digits=quote.target_digits)
