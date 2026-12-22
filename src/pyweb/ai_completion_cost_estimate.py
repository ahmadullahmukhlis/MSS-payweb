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


def price_catalog(prices):
    if not isinstance(prices,dict) or len(prices)>1000 or any(not isinstance(k,str) or not 1<=len(k)<=256 or not isinstance(v,TokenPrice) for k,v in prices.items()):raise ValueError('Invalid price catalog')
    for v in prices.values():_rate(v.input_per_million);_rate(v.output_per_million)
    return dict(prices)


def price_documents(prices):
    return {k:{'input_per_million':v.input_per_million,'output_per_million':v.output_per_million} for k,v in price_catalog(prices).items()}


def price_from_documents(rows):
    if not isinstance(rows,dict) or len(rows)>1000 or any(not isinstance(v,dict) or set(v)!={'input_per_million','output_per_million'} for v in rows.values()):raise ValueError('Invalid price documents')
    return price_catalog({k:TokenPrice(**v) for k,v in rows.items()})


def price_changes(previous,current):
    a,b=map(price_catalog,(previous,current))
    return {'added':tuple(sorted(b.keys()-a.keys())),'removed':tuple(sorted(a.keys()-b.keys())),'changed':tuple(sorted(k for k in a.keys()&b.keys() if (_rate(a[k].input_per_million),_rate(a[k].output_per_million))!=(_rate(b[k].input_per_million),_rate(b[k].output_per_million))))}


def estimate_token_budget(model,input_tokens,output_tokens,prices):
    if any(type(v) is not int or not 0<=v<=10**9 for v in (input_tokens,output_tokens)) or input_tokens+output_tokens>10**9 or model not in price_catalog(prices):raise ValueError('Invalid token budget')
    price=prices[model]
    with localcontext() as ctx:
        ctx.prec=100
        return (_rate(price.input_per_million)*input_tokens+_rate(price.output_per_million)*output_tokens)/Decimal(1000000)


def estimate_max_output_tokens(model,input_tokens,prices,*,budget,maximum=1000000):
    if type(maximum) is not int or not 0<=maximum<=10**9:raise ValueError('Invalid output cap')
    base=estimate_token_budget(model,input_tokens,0,prices);cap=_rate(budget);rate=_rate(prices[model].output_per_million)
    if base>cap:raise ValueError('Input exceeds budget')
    with localcontext() as ctx:
        ctx.prec=100
        return min(maximum,int((cap-base)*1000000/rate)) if rate else maximum


def cost_budget_report(usages,prices,*,budget,maximum=1000):
    total=estimate_batch_cost(usages,prices,maximum=maximum);cap=_rate(budget)
    with localcontext() as ctx:
        ctx.prec=100
        return {**total,'remaining':max(Decimal(0),cap-total['total_cost']),'within_budget':total['total_cost']<=cap}


def cost_budget_require(usages,prices,*,budget,maximum=1000):
    row=cost_budget_report(usages,prices,budget=budget,maximum=maximum)
    if not row['within_budget']:raise RuntimeError('Cost budget exceeded')
    return row


def cost_estimate_compare(model,input_tokens,output_tokens,prices):
    rows=price_catalog(prices);base=estimate_token_budget(model,input_tokens,output_tokens,rows)
    with localcontext() as ctx:
        ctx.prec=100
        return {k:estimate_token_budget(k,input_tokens,output_tokens,rows)-base for k in rows}


def cost_quote(model,input_tokens,output_tokens,prices,*,budget):
    cost=estimate_token_budget(model,input_tokens,output_tokens,prices);cap=_rate(budget)
    return {'model':model,'estimated_cost':cost,'admitted':cost<=cap}

def cost_reservation_catalog(requests,prices):
    if not isinstance(requests,dict) or len(requests)>1000:raise ValueError("Invalid request inventory")
    result={}
    for key,row in requests.items():
        if not isinstance(key,str) or not key or not isinstance(row,dict) or set(row)!={"model","input_tokens","output_tokens"}:raise ValueError("Invalid request")
        result[key]=estimate_token_budget(**row,prices=prices)
    return result

def cost_reservation_total(reservations):
    if not isinstance(reservations,dict) or len(reservations)>1000 or any(not isinstance(v,Decimal) or not v.is_finite() or v<0 for v in reservations.values()):raise ValueError("Invalid reservation")
    with localcontext() as ctx:
        ctx.prec=100
        return sum(reservations.values(),Decimal(0))

def cost_reservation_plan(requests,prices,*,budget):
    rows=cost_reservation_catalog(requests,prices);cap=_rate(budget);total=cost_reservation_total(rows)
    with localcontext() as ctx:
        ctx.prec=100
        return {"reservations":rows,"reserved":total,"remaining":max(Decimal(0),cap-total),"admitted":total<=cap}

def cost_reservation_require(requests,prices,*,budget):
    row=cost_reservation_plan(requests,prices,budget=budget)
    if not row["admitted"]:raise ValueError("Cost budget exceeded")
    return row

def cost_reservation_settle(reservations,actual):
    cost_reservation_total(reservations);cost_reservation_total(actual)
    if not actual.keys()<=reservations.keys():raise ValueError("Unknown reservation")
    with localcontext() as ctx:
        ctx.prec=100
        return {k:{"reserved":reservations[k],"actual":v,"delta":v-reservations[k],"overrun":v>reservations[k]} for k,v in actual.items()}

def cost_reservation_pending(reservations,actual):
    cost_reservation_settle(reservations,actual)
    return {k:v for k,v in reservations.items() if k not in actual}

def cost_reservation_release(reservations,actual):
    rows=cost_reservation_settle(reservations,actual)
    with localcontext() as ctx:
        ctx.prec=100
        return sum((max(Decimal(0),-r["delta"]) for r in rows.values()),Decimal(0))

def cost_reservation_overruns(reservations,actual):
    return tuple(k for k,v in cost_reservation_settle(reservations,actual).items() if v["overrun"])

def cost_reservation_reconcile(reservations,actual,*,budget):
    pending=cost_reservation_pending(reservations,actual);cap=_rate(budget)
    with localcontext() as ctx:
        ctx.prec=100
        spent=cost_reservation_total(actual);reserved=cost_reservation_total(pending)
        return {"spent":spent,"pending":reserved,"remaining":max(Decimal(0),cap-spent-reserved),"within_budget":spent+reserved<=cap,"overruns":cost_reservation_overruns(reservations,actual)}

def cost_reservation_document(report):
    return {k:str(v) if isinstance(v,Decimal) else v for k,v in report.items()}
