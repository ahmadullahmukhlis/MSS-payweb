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

def aging_bucket(due,as_of):
    if type(due) is not date or type(as_of) is not date: raise ValueError('Invalid dates')
    days=(as_of-due).days
    return 'current' if days<=0 else '1_30' if days<=30 else '31_60' if days<=60 else '61_90' if days<=90 else '90_plus'

def aging_totals(invoices,**options):
    return {k:sum(v.values()) for k,v in aging_report(invoices,**options).items()}

def aging_overdue_totals(invoices,**options):
    return {k:sum(v.values())-v['current'] for k,v in aging_report(invoices,**options).items()}

def aging_current_totals(invoices,**options):
    return {k:v['current'] for k,v in aging_report(invoices,**options).items()}

def aging_overdue_ratios(invoices,**options):
    from fractions import Fraction
    return {k:Fraction(sum(v.values())-v['current'],sum(v.values())) for k,v in aging_report(invoices,**options).items()}

def aging_select_bucket(invoices,bucket,*,as_of,maximum=1000):
    if bucket not in ('current','1_30','31_60','61_90','90_plus') or type(maximum) is not int or not 1<=maximum<=10000: raise ValueError('Invalid policy')
    rows=tuple(islice(invoices,maximum+1));aging_report(rows,as_of=as_of,maximum=maximum)
    return tuple(dict(v) for v in rows if v['outstanding_minor'] and aging_bucket(v['due'],as_of)==bucket)

def aging_bucket_counts(invoices,*,as_of,maximum=1000):
    if type(maximum) is not int or not 1<=maximum<=10000: raise ValueError('Invalid budget')
    rows=tuple(islice(invoices,maximum+1));aging_report(rows,as_of=as_of,maximum=maximum)
    result={}
    for v in rows:
        if v['outstanding_minor']:
            counts=result.setdefault(v['currency'],dict.fromkeys(('current','1_30','31_60','61_90','90_plus'),0));counts[aging_bucket(v['due'],as_of)]+=1
    return result

def aging_oldest(invoices,*,as_of,maximum=1000):
    if type(maximum) is not int or not 1<=maximum<=10000: raise ValueError('Invalid budget')
    rows=tuple(islice(invoices,maximum+1));aging_report(rows,as_of=as_of,maximum=maximum);result={}
    for v in rows:
        if v['outstanding_minor'] and v['due']<as_of and (v['currency'] not in result or v['due']<result[v['currency']]): result[v['currency']]=v['due']
    return result

def aging_require_overdue_budget(invoices,limits,**options):
    if not isinstance(limits,dict) or any(not isinstance(k,str) or not re.fullmatch(r'[A-Z]{3}',k) or type(v) is not int or v<0 for k,v in limits.items()): raise ValueError('Invalid limits')
    actual=aging_overdue_totals(invoices,**options)
    if any(v>limits.get(k,0) for k,v in actual.items()): raise ValueError('Overdue budget exceeded')
    return actual

def aging_comparison(previous,current,*,as_of,maximum=1000):
    a,b=(aging_report(v,as_of=as_of,maximum=maximum) for v in (previous,current))
    return {k:{bucket:b.get(k,{}).get(bucket,0)-a.get(k,{}).get(bucket,0) for bucket in ('current','1_30','31_60','61_90','90_plus')} for k in sorted(a.keys()|b.keys())}
