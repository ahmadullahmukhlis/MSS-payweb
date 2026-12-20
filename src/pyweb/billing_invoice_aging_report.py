"""Summarize outstanding invoice balances; no payment provider mutations."""
from datetime import date
from itertools import islice
import re
def aging_report(invoices,*,as_of,maximum=1000):
    if type(as_of) is not date or type(maximum) is not int or not 1<=maximum<=10000:
        raise ValueError("Invalid aging policy")
    rows=list(islice(invoices,maximum+1))
    if len(rows)>maximum: raise ValueError("Invoice inventory exceeded")
    result={}
    seen=set()
    for row in rows:
        if not isinstance(row,dict): raise ValueError("Invalid invoice")
        identity,currency,due,amount=(row.get(k) for k in ("id","currency","due","outstanding_minor"))
        if not isinstance(identity,str) or not identity or identity in seen or not isinstance(currency,str) or not re.fullmatch(r"[A-Z]{3}",currency) or type(due) is not date or type(amount) is not int or not 0<=amount<=10**15:
            raise ValueError("Invalid invoice")
        seen.add(identity)
        if not amount: continue
        days=(as_of-due).days
        bucket="current" if days<=0 else "1_30" if days<=30 else "31_60" if days<=60 else "61_90" if days<=90 else "90_plus"
        totals=result.setdefault(currency,dict.fromkeys(("current","1_30","31_60","61_90","90_plus"),0))
        totals[bucket]+=amount
    return dict(sorted(result.items()))


def aging_account_summary(invoices,*,as_of,maximum=1000):
    """Group open balances by account and currency; never combine currency amounts."""
    if type(maximum) is not int or not 1<=maximum<=10000:
        raise ValueError("Invalid invoice inventory budget")
    rows=list(islice(invoices,maximum+1))
    # Existing report validates the entire inventory, including globally unique IDs.
    totals=aging_report(rows,as_of=as_of,maximum=maximum)
    groups={}
    for row in rows:
        account=row.get("account")
        if not isinstance(account,str) or not 1<=len(account)<=160 or not account.strip() or not account.isprintable():
            raise ValueError("Invalid invoice account")
        if row["outstanding_minor"]:
            groups.setdefault(account,[]).append(row)
    return {"currencies":totals,"accounts":{
        account:aging_report(group,as_of=as_of,maximum=maximum)
        for account,group in sorted(groups.items())}}
