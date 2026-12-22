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


def checked_prices(catalog,plans,expectations,*,maximum=100):
    """Inspect a bounded set of plans after validating all requested expectations."""
    from itertools import islice
    if not isinstance(catalog,PriceCatalog) or type(maximum) is not int or not 1<=maximum<=100:
        raise ValueError("Invalid catalog policy")
    if isinstance(plans,(str,bytes)):
        raise ValueError("Expected a plan inventory")
    rows=list(islice(plans,maximum+1))
    if not 1<=len(rows)<=maximum or any(not isinstance(p,str) or not p.strip() or len(p)>160 or not p.isprintable() for p in rows) or len(set(rows))!=len(rows):
        raise ValueError("Invalid plan inventory")
    if not isinstance(expectations,dict) or not 1<=len(expectations)<=100:
        raise ValueError("Invalid expectation inventory")
    for plan in rows:
        rule=expectations.get(plan)
        if not isinstance(rule,PriceExpectation) or not isinstance(rule.currency,str) or not re.fullmatch(r"[a-z]{3}",rule.currency) or type(rule.amount_minor) is not int or not 0<=rule.amount_minor<=10**15 or rule.interval not in (None,"day","week","month","year"):
            raise ValueError("Invalid price expectation")
    return {plan:checked_price(catalog,plan,expectations) for plan in rows}

def validate_expectations(expectations):
    if not isinstance(expectations,dict) or not 1<=len(expectations)<=100: raise ValueError('Invalid expectations')
    for key,rule in expectations.items():
        if not isinstance(key,str) or not 1<=len(key)<=160 or not key.strip() or not key.isprintable() or not isinstance(rule,PriceExpectation) or not isinstance(rule.currency,str) or not re.fullmatch(r'[a-z]{3}',rule.currency) or type(rule.amount_minor) is not int or not 0<=rule.amount_minor<=10**15 or rule.interval not in (None,'day','week','month','year'): raise ValueError('Invalid expectation')
    return dict(expectations)

def expectation_document(expectations):
    from dataclasses import asdict
    return {k:asdict(v) for k,v in sorted(validate_expectations(expectations).items())}

def expectation_from_document(document):
    if not isinstance(document,dict) or not 1<=len(document)<=100 or any(not isinstance(v,dict) or set(v)!={'currency','amount_minor','interval'} for v in document.values()): raise ValueError('Invalid document')
    return validate_expectations({k:PriceExpectation(**v) for k,v in document.items()})

def expectation_currencies(expectations):
    return tuple(sorted({v.currency for v in validate_expectations(expectations).values()}))

def expectation_groups(expectations):
    result={}
    for k,v in validate_expectations(expectations).items(): result.setdefault((v.currency,v.interval),[]).append(k)
    return {k:tuple(sorted(v)) for k,v in result.items()}

def expectation_changes(before,after):
    a,b=map(validate_expectations,(before,after))
    return {'added':tuple(sorted(b.keys()-a.keys())),'removed':tuple(sorted(a.keys()-b.keys())),'changed':tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}

def expectation_digest(expectations):
    import hashlib,json
    return hashlib.sha256(json.dumps(expectation_document(expectations),sort_keys=True,separators=(',',':')).encode()).hexdigest()

def expectation_price_deltas(before,after):
    a,b=map(validate_expectations,(before,after))
    return {k:b[k].amount_minor-a[k].amount_minor for k in sorted(a.keys()&b.keys()) if (a[k].currency,a[k].interval)==(b[k].currency,b[k].interval)}

def expectation_require_unchanged(before,after):
    if any(expectation_changes(before,after).values()): raise ValueError('Price contract changed')
    return True

def checked_catalog_report(catalog,expectations):
    rows=validate_expectations(expectations);actual=checked_prices(catalog,list(rows),rows)
    return {'checked':tuple(sorted(actual)),'digest':expectation_digest(rows)}

def expectation_require_digest(expectations,expected):
    import hmac
    rows=validate_expectations(expectations)
    if not isinstance(expected,str) or not hmac.compare_digest(expectation_digest(rows),expected):raise ValueError('Price contract mismatch')
    return rows

def expectation_select(expectations,plans):
    rows=validate_expectations(expectations)
    if not isinstance(plans,(list,tuple)) or not plans or len(plans)>100 or len(set(plans))!=len(plans) or any(k not in rows for k in plans):raise ValueError('Unknown plan')
    return {k:rows[k] for k in plans}

def expectation_merge(left,right):
    a,b=map(validate_expectations,(left,right))
    if any(a[k]!=b[k] for k in a.keys()&b.keys()):raise ValueError('Conflicting price expectation')
    return validate_expectations({**a,**b})

def expectation_require_currency(expectations,currency):
    rows=validate_expectations(expectations)
    if any(v.currency!=currency for v in rows.values()):raise ValueError('Currency mismatch')
    return rows

def expectation_require_interval(expectations,interval):
    rows=validate_expectations(expectations)
    if any(v.interval!=interval for v in rows.values()):raise ValueError('Interval mismatch')
    return rows

def expectation_require_compatible(before,after):
    a,b=map(validate_expectations,(before,after))
    if a.keys()!=b.keys() or any((a[k].currency,a[k].interval)!=(b[k].currency,b[k].interval) for k in a):raise ValueError('Incompatible price contracts')
    return expectation_price_deltas(a,b)

def expectation_require_delta_budget(before,after,maximum):
    if type(maximum) is not int or maximum<0:raise ValueError('Invalid price delta budget')
    deltas=expectation_require_compatible(before,after)
    if any(abs(v)>maximum for v in deltas.values()):raise ValueError('Price delta exceeds budget')
    return deltas

def expectation_quote_total(expectations,quantities):
    rows=validate_expectations(expectations)
    if not isinstance(quantities,dict) or not quantities or len(quantities)>100 or any(k not in rows or type(v) is not int or not 1<=v<=1000000 for k,v in quantities.items()):raise ValueError('Invalid quantities')
    selected=expectation_select(rows,list(quantities));groups=expectation_groups(selected)
    if len(groups)!=1:raise ValueError('Mixed price units')
    currency,interval=next(iter(groups))
    return {'currency':currency,'interval':interval,'amount_minor':sum(rows[k].amount_minor*v for k,v in quantities.items())}

def expectation_require_quote_budget(expectations,quantities,maximum):
    if type(maximum) is not int or maximum<0:raise ValueError('Invalid quote budget')
    quote=expectation_quote_total(expectations,quantities)
    if quote['amount_minor']>maximum:raise ValueError('Quote exceeds budget')
    return quote

def checked_catalog_quote(catalog,expectations,quantities,*,maximum):
    quote=expectation_require_quote_budget(expectations,quantities,maximum)
    checked=checked_prices(catalog,list(quantities),expectations)
    return {**quote,'prices':checked,'contract':expectation_digest(expectation_select(expectations,list(quantities)))}
