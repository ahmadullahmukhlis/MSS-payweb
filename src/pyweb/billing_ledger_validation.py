from collections import defaultdict

def reconcile(expected,actual):
    def group(rows):
        result={}
        for row in rows:
            key=row["reference"]
            if not isinstance(key,str) or not key or key in result: raise ValueError("Invalid or duplicate reference")
            amount=row["amount_minor"]
            currency=row["currency"]
            if type(amount) is not int or not isinstance(currency,str) or len(currency)!=3 or not currency.isascii() or not currency.isalpha(): raise ValueError("Invalid amount or currency")
            result[key]=(currency.upper(),amount)
        return result
    left,right=group(expected),group(actual)
    matched=[]; mismatched=[]; totals=defaultdict(int)
    for key in sorted(left.keys()|right.keys()):
        a,b=left.get(key),right.get(key)
        if a==b: matched.append(key)
        else: mismatched.append({"reference":key,"expected":a,"actual":b})
        if a: totals[a[0]]+=a[1]
        if b: totals[b[0]]-=b[1]
    return {"matched":matched,"exceptions":mismatched,"difference_minor":dict(sorted(totals.items()))}

def bounded_reconcile(expected,actual,*,limit=10000):
    from itertools import islice
    if type(limit) is not int or not 1<=limit<=100000:raise ValueError("Invalid ledger limit")
    left=list(islice(expected,limit+1));right=list(islice(actual,limit+1))
    if len(left)>limit or len(right)>limit:raise ValueError("Ledger row budget exceeded")
    return reconcile(left,right)

def missing_references(result):
    return tuple(r["reference"] for r in result["exceptions"] if r["actual"] is None)

def unexpected_references(result):
    return tuple(r["reference"] for r in result["exceptions"] if r["expected"] is None)

def amount_mismatches(result):
    return tuple(r["reference"] for r in result["exceptions"] if r["expected"] is not None and r["actual"] is not None and r["expected"][0]==r["actual"][0] and r["expected"][1]!=r["actual"][1])

def currency_mismatches(result):
    return tuple(r["reference"] for r in result["exceptions"] if r["expected"] is not None and r["actual"] is not None and r["expected"][0]!=r["actual"][0])

def nonzero_differences(result):
    return {currency:amount for currency,amount in result["difference_minor"].items() if amount}

def is_reconciled(result):
    return not result["exceptions"] and not nonzero_differences(result)

def require_reconciled(result):
    if not is_reconciled(result):raise RuntimeError("Ledger reconciliation mismatch")
    return result

def reconciliation_summary(result):
    return {"matched":len(result["matched"]),"missing":len(missing_references(result)),"unexpected":len(unexpected_references(result)),"amount_mismatches":len(amount_mismatches(result)),"currency_mismatches":len(currency_mismatches(result)),"balanced":is_reconciled(result)}

def reconciliation_report(expected,actual,*,limit=10000):
    result=bounded_reconcile(expected,actual,limit=limit)
    return {"result":result,"summary":reconciliation_summary(result)}

def exception_index(result):
    rows=result['exceptions'];return {r['reference']:dict(r) for r in rows}

def exception_count(result):
    return len(result['exceptions'])

def reference_count(result):
    return len(result['matched'])+exception_count(result)

def match_ratio(result):
    from fractions import Fraction
    count=reference_count(result)
    return Fraction(len(result['matched']),count) if count else None

def exception_categories(result):
    return {'missing':missing_references(result),'unexpected':unexpected_references(result),'amount':amount_mismatches(result),'currency':currency_mismatches(result)}

def exception_absolute_differences(result):
    totals=defaultdict(int)
    for row in result['exceptions']:
        a,b=row['expected'],row['actual']
        if a is not None and b is not None and a[0]==b[0]: totals[a[0]]+=abs(a[1]-b[1])
        else:
            if a is not None: totals[a[0]]+=abs(a[1])
            if b is not None: totals[b[0]]+=abs(b[1])
    return dict(sorted(totals.items()))

def exception_require_budget(result,limits):
    if not isinstance(limits,dict) or any(type(v) is not int or v<0 for v in limits.values()): raise ValueError('Invalid budget')
    actual=exception_absolute_differences(result)
    if any(v>limits.get(k,0) for k,v in actual.items()): raise ValueError('Reconciliation budget exceeded')
    return actual

def exception_currency_report(result,currency):
    if not isinstance(currency,str) or len(currency)!=3 or not currency.isascii() or not currency.isalpha(): raise ValueError('Invalid currency')
    currency=currency.upper()
    return tuple(row['reference'] for row in result['exceptions'] if any(v is not None and v[0]==currency for v in (row['expected'],row['actual'])))

def reconciliation_require_match_ratio(result,minimum):
    if type(minimum) not in (int,float) or not 0<=minimum<=1: raise ValueError('Invalid ratio')
    ratio=match_ratio(result)
    if ratio is None or ratio<minimum: raise ValueError('Insufficient matches')
    return ratio

def reconciliation_audit(expected,actual,*,limit=10000):
    result=bounded_reconcile(expected,actual,limit=limit)
    return {'summary':reconciliation_summary(result),'absolute_differences':exception_absolute_differences(result),'categories':exception_categories(result)}
