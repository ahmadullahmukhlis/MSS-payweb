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

