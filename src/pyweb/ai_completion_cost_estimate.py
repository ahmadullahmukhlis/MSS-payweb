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


def estimate_batch_cost(usages,prices,*,maximum=1000,max_cost=None):
    """Calculate bounded costs in one caller-defined currency without retaining content."""
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=10000:
        raise ValueError("Invalid usage inventory budget")
    ceiling=None if max_cost is None else _rate(max_cost)
    rows=list(islice(usages,maximum+1))
    if len(rows)>maximum: raise ValueError("Usage inventory exceeded")
    with localcontext() as ctx:
        ctx.prec=100
        totals={k:Decimal(0) for k in ("input_cost","output_cost","total_cost")}
        models={}
        for usage in rows:
            cost=estimate_cost(usage,prices)
            bucket=models.setdefault(usage.model,{**{k:Decimal(0) for k in totals},"calls":0})
            for key in totals:
                totals[key]+=cost[key]
                bucket[key]+=cost[key]
            bucket["calls"]+=1
            if ceiling is not None and totals["total_cost"]>ceiling:
                raise ValueError("Completion cost ceiling exceeded")
        return {**totals,"calls":len(rows),"models":dict(sorted(models.items()))}
