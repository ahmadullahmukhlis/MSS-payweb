"""Estimate cost from reported usage and caller-supplied decimal prices."""
from dataclasses import dataclass
from decimal import Decimal,localcontext,InvalidOperation
from .ai_usage import CompletionResult

@dataclass(frozen=True)
class TokenPrice:
    input_per_million:str
    output_per_million:str

def _rate(value):
    if not isinstance(value,str) or not 1<=len(value)<=64: raise ValueError("Invalid price")
    try: rate=Decimal(value)
    except InvalidOperation: raise ValueError("Invalid price") from None
    if not rate.is_finite() or not 0<=rate<=Decimal("1000000") or len(rate.as_tuple().digits)>32 or not -24<=rate.as_tuple().exponent<=24: raise ValueError("Invalid price")
    return rate

def estimate_cost(usage,prices):
    if not isinstance(usage,CompletionResult) or not isinstance(prices,dict) or usage.model not in prices:
        raise ValueError("Unknown usage or model")
    if any(type(v) is not int or not 0<=v<=10**9 for v in (usage.input_tokens,usage.output_tokens,usage.total_tokens)) or usage.total_tokens!=usage.input_tokens+usage.output_tokens:
        raise ValueError("Invalid token usage")
    price=prices[usage.model]
    if not isinstance(price,TokenPrice): raise ValueError("Invalid price entry")
    a,b=_rate(price.input_per_million),_rate(price.output_per_million)
    with localcontext() as ctx:
        ctx.prec=100
        left=a*usage.input_tokens/1000000
        right=b*usage.output_tokens/1000000
        return {"input_cost":left,"output_cost":right,"total_cost":left+right}
