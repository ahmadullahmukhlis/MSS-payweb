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

def aging_invoice_index(invoices,*,as_of,maximum=1000):
    rows=tuple(islice(invoices,maximum+1));aging_report(rows,as_of=as_of,maximum=maximum)
    return {r["id"]:dict(r) for r in rows}

def aging_migrations(previous,current,*,previous_date,current_date,maximum=1000):
    if type(previous_date) is not date or type(current_date) is not date or current_date<previous_date:raise ValueError("Invalid comparison period")
    a=aging_invoice_index(previous,as_of=previous_date,maximum=maximum);b=aging_invoice_index(current,as_of=current_date,maximum=maximum)
    for k in a.keys()&b.keys():
        if a[k]["currency"]!=b[k]["currency"]:raise ValueError("Invoice currency changed")
    return tuple({"id":k,"currency":b[k]["currency"],"previous":aging_bucket(a[k]["due"],previous_date),"current":aging_bucket(b[k]["due"],current_date),"previous_minor":a[k]["outstanding_minor"],"current_minor":b[k]["outstanding_minor"]} for k in a if k in b)

def aging_migration_totals(migrations):
    result={}
    for r in migrations:
        key=(r["currency"],r["previous"],r["current"])
        result[key]=result.get(key,0)+r["current_minor"]
    return result

def aging_new_overdue(migrations):
    return tuple(r["id"] for r in migrations if r["previous"]=="current" and r["current"]!="current" and r["current_minor"]>0)

def aging_resolved(migrations):
    return tuple(r["id"] for r in migrations if r["previous_minor"]>0 and r["current_minor"]==0)

def aging_collection_candidates(invoices,*,as_of,currency,limit=100,minimum=1):
    if type(limit) is not int or not 1<=limit<=1000 or type(minimum) is not int or minimum<1 or not isinstance(currency,str) or not re.fullmatch(r"[A-Z]{3}",currency):raise ValueError("Invalid collection policy")
    rows=aging_invoice_index(invoices,as_of=as_of)
    return tuple(sorted((r for r in rows.values() if r["currency"]==currency and r["due"]<as_of and r["outstanding_minor"]>=minimum),key=lambda r:(r["due"],-r["outstanding_minor"],r["id"]))[:limit])

def aging_authorized_candidates(invoices,*,actor,authorize,**options):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize):raise PermissionError("Collection inventory denied")
    return tuple(r for r in aging_collection_candidates(invoices,**options) if sync_call(authorize,actor,r["id"]) is True)

def aging_due_window(invoices,*,as_of,days=30):
    from datetime import timedelta
    if type(days) is not int or not 1<=days<=365:raise ValueError("Invalid window")
    rows=aging_invoice_index(invoices,as_of=as_of);result={}
    for row in rows.values():
        if as_of<=row["due"]<=as_of+timedelta(days=days):result[row["currency"]]=result.get(row["currency"],0)+row["outstanding_minor"]
    return result

def aging_currency_selection(invoices,*,as_of,currency):
    if not isinstance(currency,str) or not re.fullmatch(r"[A-Z]{3}",currency):raise ValueError("Invalid currency")
    return tuple(r for r in aging_invoice_index(invoices,as_of=as_of).values() if r["currency"]==currency)

def aging_snapshot_document(invoices,*,as_of):
    rows=aging_invoice_index(invoices,as_of=as_of)
    return {"as_of":as_of.isoformat(),"invoices":[{"id":r["id"],"currency":r["currency"],"due":r["due"].isoformat(),"outstanding_minor":r["outstanding_minor"]} for r in rows.values()],"totals":aging_report(rows.values(),as_of=as_of)}



def aging_transition_rows(previous,current,*,previous_date,current_date,maximum=1000):
    if type(previous_date) is not date or type(current_date) is not date or current_date<previous_date: raise ValueError('Invalid dates')
    a=aging_invoice_index(previous,as_of=previous_date,maximum=maximum);b=aging_invoice_index(current,as_of=current_date,maximum=maximum)
    result=[]
    for k in sorted(a.keys()|b.keys()):
        old=a.get(k);new=b.get(k)
        if old and new and old['currency']!=new['currency']: raise ValueError('Invoice currency changed')
        result.append({'id':k,'currency':(new or old)['currency'],'before':old['outstanding_minor'] if old else 0,'after':new['outstanding_minor'] if new else 0,'from_bucket':aging_bucket(old['due'],previous_date) if old else None,'to_bucket':aging_bucket(new['due'],current_date) if new else None})
    return tuple(result)

def aging_transition_totals(previous,current,**options):
    result={}
    for row in aging_transition_rows(previous,current,**options):
        v=result.setdefault(row['currency'],{'increased':0,'decreased':0,'net':0})
        delta=row['after']-row['before'];v['increased']+=max(0,delta);v['decreased']+=max(0,-delta);v['net']+=delta
    return result

def aging_migration_matrix(previous,current,**options):
    result={}
    for row in aging_transition_rows(previous,current,**options):
        if row['before'] and row['after']:
            key=(row['from_bucket'],row['to_bucket'])
            matrix=result.setdefault(row['currency'],{})
            matrix[key]=matrix.get(key,0)+min(row['before'],row['after'])
    return result

def aging_require_nonincreasing(previous,current,**options):
    rows=aging_transition_rows(previous,current,**options)
    if any(v['after']>v['before'] for v in rows): raise ValueError('Outstanding balance increased')
    return rows

def aging_collectible(invoices,*,as_of,minimum_days=1,maximum=1000):
    if type(minimum_days) is not int or minimum_days<0: raise ValueError('Invalid days')
    rows=aging_invoice_index(invoices,as_of=as_of,maximum=maximum)
    return tuple(dict(v) for v in sorted(rows.values(),key=lambda v:(v['due'],v['id'])) if v['outstanding_minor'] and (as_of-v['due']).days>=minimum_days)

def aging_collection_plan(invoices,limits,*,as_of,minimum_days=1,maximum=1000):
    if not isinstance(limits,dict) or any(type(v) is not int or v<0 for v in limits.values()): raise ValueError('Invalid limits')
    remaining=dict(limits);result=[]
    for v in aging_collectible(invoices,as_of=as_of,minimum_days=minimum_days,maximum=maximum):
        c=v['currency'];amount=min(v['outstanding_minor'],remaining.get(c,0))
        if amount: result.append({'id':v['id'],'currency':c,'amount_minor':amount});remaining[c]-=amount
    return tuple(result)

def aging_invoice_documents(invoices,*,as_of,maximum=1000):
    return tuple({'id':v['id'],'currency':v['currency'],'due':v['due'].isoformat(),'outstanding_minor':v['outstanding_minor']} for v in sorted(aging_invoice_index(invoices,as_of=as_of,maximum=maximum).values(),key=lambda v:v['id']))

def aging_snapshot_digest(invoices,*,as_of,maximum=1000):
    import json,hashlib
    rows=aging_invoice_documents(invoices,as_of=as_of,maximum=maximum)
    return hashlib.sha256(json.dumps({'date':as_of.isoformat(),'rows':rows},sort_keys=True,separators=(',',':')).encode()).hexdigest()

def aging_require_snapshot(invoices,expected,*,as_of,maximum=1000):
    import hmac
    rows=tuple(islice(invoices,maximum+1))
    if not isinstance(expected,str) or not hmac.compare_digest(aging_snapshot_digest(rows,as_of=as_of,maximum=maximum),expected): raise ValueError('Invoice snapshot mismatch')
    return aging_report(rows,as_of=as_of,maximum=maximum)
