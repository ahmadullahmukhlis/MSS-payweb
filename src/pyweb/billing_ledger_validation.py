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
