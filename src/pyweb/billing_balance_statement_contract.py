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
