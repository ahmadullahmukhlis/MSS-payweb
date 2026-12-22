"""Validate ordered customer credit/debit movements against opening balance."""
from itertools import islice
import re
def balance_statement(opening,entries,*,currency,maximum=1000):
    if type(opening) is not int or abs(opening)>10**15 or not isinstance(currency,str) or not re.fullmatch(r"[A-Z]{3}",currency) or type(maximum) is not int or not 1<=maximum<=10000:
        raise ValueError("Invalid opening statement")
    rows=list(islice(entries,maximum+1))
    if len(rows)>maximum: raise ValueError("Statement inventory exceeded")
    balance=opening
    credits=debits=0
    previous=None
    seen=set()
    for row in rows:
        if not isinstance(row,dict): raise ValueError("Invalid movement")
        identity,seq,amount,end=(row.get(k) for k in ("id","sequence","amount_minor","ending_minor"))
        if not isinstance(identity,str) or not identity or identity in seen or type(seq) is not int or seq<0 or (previous is not None and seq<=previous) or type(amount) is not int or not 0<abs(amount)<=10**15 or type(end) is not int or row.get("currency")!=currency:
            raise ValueError("Invalid movement")
        seen.add(identity);previous=seq
        balance+=amount
        if balance!=end or abs(balance)>10**15: raise ValueError("Balance continuity mismatch")
        credits+=max(0,-amount);debits+=max(0,amount)
    return {"currency":currency,"opening_minor":opening,"closing_minor":balance,"credits_minor":credits,"debits_minor":debits,"count":len(rows)}

def statement_net(report):
    return report['debits_minor']-report['credits_minor']

def statement_reconcile(report):
    if not isinstance(report,dict) or any(type(report.get(k)) is not int for k in ('opening_minor','closing_minor','credits_minor','debits_minor','count')) or any(report[k]<0 for k in ('credits_minor','debits_minor','count')): raise ValueError('Invalid report')
    if report['opening_minor']+statement_net(report)!=report['closing_minor']: raise ValueError('Statement mismatch')
    return dict(report)

def statement_require_closing(report,expected):
    if type(expected) is not int: raise ValueError('Invalid balance')
    row=statement_reconcile(report)
    if row['closing_minor']!=expected: raise ValueError('Closing balance mismatch')
    return row

def statement_turnover(report):
    row=statement_reconcile(report)
    return row['credits_minor']+row['debits_minor']

def statement_change_report(report):
    row=statement_reconcile(report)
    return {'net_minor':statement_net(row),'turnover_minor':statement_turnover(row),'movement_count':row['count']}

def statement_join(left,right):
    a,b=map(statement_reconcile,(left,right))
    if a['currency']!=b['currency'] or a['closing_minor']!=b['opening_minor']: raise ValueError('Statement continuity mismatch')
    return {'currency':a['currency'],'opening_minor':a['opening_minor'],'closing_minor':b['closing_minor'],'credits_minor':a['credits_minor']+b['credits_minor'],'debits_minor':a['debits_minor']+b['debits_minor'],'count':a['count']+b['count']}

def statement_digest(report):
    import json,hashlib
    return hashlib.sha256(json.dumps(statement_reconcile(report),sort_keys=True,separators=(',',':')).encode()).hexdigest()

def statement_require_currency(report,currency):
    row=statement_reconcile(report)
    if not isinstance(currency,str) or not re.fullmatch(r'[A-Z]{3}',currency) or row.get('currency')!=currency: raise ValueError('Currency mismatch')
    return row

def statement_compare(left,right):
    a,b=map(statement_reconcile,(left,right))
    if a['currency']!=b['currency']: raise ValueError('Currency mismatch')
    return {k:b[k]-a[k] for k in ('opening_minor','closing_minor','credits_minor','debits_minor','count')}

def statement_require_turnover(report,maximum):
    if type(maximum) is not int or maximum<0: raise ValueError('Invalid turnover budget')
    if statement_turnover(report)>maximum: raise ValueError('Turnover exceeded')
    return statement_reconcile(report)

def statement_entry_document(row):
    if not isinstance(row,dict) or set(row)!={"id","sequence","amount_minor","ending_minor","currency"}:raise ValueError("Invalid movement document")
    return dict(row)

def statement_page(opening,entries,*,currency,maximum=1000,previous_sequence=None):
    rows=tuple(islice(entries,maximum+1))
    report=balance_statement(opening,rows,currency=currency,maximum=maximum)
    if previous_sequence is not None and (type(previous_sequence) is not int or previous_sequence<0 or rows and rows[0]["sequence"]<=previous_sequence):raise ValueError("Statement sequence mismatch")
    return {"report":report,"entries":tuple(statement_entry_document(row) for row in rows),"last_sequence":rows[-1]["sequence"] if rows else previous_sequence}

def statement_pages(opening,pages,*,currency,max_pages=100,maximum=1000):
    if type(max_pages) is not int or not 1<=max_pages<=100:raise ValueError("Invalid page budget")
    pages=tuple(islice(pages,max_pages+1))
    if len(pages)>max_pages:raise ValueError("Page limit exceeded")
    seen=set();last=None;result=[]
    for entries in pages:
        page=statement_page(opening,entries,currency=currency,maximum=maximum,previous_sequence=last)
        ids={r["id"] for r in page["entries"]}
        if seen&ids:raise ValueError("Duplicate movement across pages")
        seen.update(ids);last=page["last_sequence"];opening=page["report"]["closing_minor"];result.append(page)
    return tuple(result)

def statement_pages_report(opening,pages,*,currency,**options):
    result=balance_statement(opening,[],currency=currency)
    for page in statement_pages(opening,pages,currency=currency,**options):result=statement_join(result,page["report"])
    return result

def statement_entry_fingerprint(row):
    import hashlib,json
    row=statement_entry_document(row)
    balance_statement(row["ending_minor"]-row["amount_minor"],[row],currency=row["currency"])
    return hashlib.sha256(json.dumps(row,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def statement_page_fingerprint(page):
    import hashlib,json
    return hashlib.sha256(json.dumps(page,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def statement_require_page(page,expected):
    import hmac
    if not isinstance(expected,str) or not re.fullmatch(r"[0-9a-f]{64}",expected) or not hmac.compare_digest(statement_page_fingerprint(page),expected):raise ValueError("Statement page changed")
    return page

def statement_movement_index(pages):
    result={}
    for page in pages:
        for row in page["entries"]:
            if row["id"] in result:raise ValueError("Duplicate movement")
            result[row["id"]]=statement_entry_fingerprint(row)
    return result

def statement_movement_changes(before,after):
    a,b=statement_movement_index(before),statement_movement_index(after)
    return {"added":tuple(k for k in b if k not in a),"removed":tuple(k for k in a if k not in b),"changed":tuple(k for k in a if k in b and a[k]!=b[k])}

def statement_authorized_report(opening,pages,*,currency,actor,customer,authorize,**options):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize) or sync_call(authorize,actor,customer) is not True:raise PermissionError("Statement denied")
    return statement_pages_report(opening,pages,currency=currency,**options)
