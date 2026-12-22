"""Read-only installment calculation; does not create invoices or charge customers."""
from dataclasses import dataclass
from datetime import date
from .calendar_periods import add_months
from .money_minor import split_minor

@dataclass(frozen=True)
class Installment:
    sequence: int
    due: date
    amount_minor: int
    currency: str

def installment_schedule(total, currency, first_due, count, *, interval_months=1, minimum_minor=1):
    if type(total) is not int or not 1 <= total <= 10**15:
        raise ValueError("Invalid installment total")
    if not isinstance(currency,str) or len(currency)!=3 or not currency.isascii() or not currency.isalpha():
        raise ValueError("Invalid currency")
    if type(first_due) is not date:
        raise TypeError("Expected date")
    if type(count) is not int or not 1 <= count <= 120:
        raise ValueError("Invalid installment count")
    if type(interval_months) is not int or not 1 <= interval_months <= 12:
        raise ValueError("Invalid interval")
    if type(minimum_minor) is not int or minimum_minor < 1 or total < count * minimum_minor:
        raise ValueError("Installment minimum not met")
    amounts = split_minor(total,count)
    return tuple(Installment(i+1,add_months(first_due,i*interval_months),amount,currency.upper())
                 for i,amount in enumerate(amounts))

def due_minor(schedule, as_of):
    if type(as_of) is not date:
        raise TypeError("Expected date")
    return sum(row.amount_minor for row in schedule if row.due <= as_of)


def installment_balance(schedule,paid_minor,as_of):
    from itertools import islice
    if type(paid_minor) is not int or paid_minor<0 or type(as_of) is not date:raise ValueError("Invalid balance input")
    rows=tuple(islice(schedule,121))
    if not 1<=len(rows)<=120 or any(not isinstance(row,Installment) or type(row.amount_minor) is not int or row.amount_minor<1 or type(row.due) is not date for row in rows):raise ValueError("Invalid schedule")
    if len({row.currency for row in rows})!=1:raise ValueError("Mixed currencies")
    total=sum(row.amount_minor for row in rows)
    if paid_minor>total:raise ValueError("Payment exceeds schedule")
    due=due_minor(rows,as_of)
    return {"total_minor":total,"paid_minor":paid_minor,"outstanding_minor":total-paid_minor,"due_minor":max(0,due-paid_minor)}

def validate_schedule(schedule):
    from itertools import islice
    import re
    rows=tuple(islice(schedule,121))
    if not 1<=len(rows)<=120 or any(not isinstance(v,Installment) or type(v.sequence) is not int or type(v.due) is not date or type(v.amount_minor) is not int or not 1<=v.amount_minor<=10**15 or not isinstance(v.currency,str) or not re.fullmatch(r'[A-Z]{3}',v.currency) for v in rows): raise ValueError('Invalid schedule')
    if tuple(v.sequence for v in rows)!=tuple(range(1,len(rows)+1)) or len({v.currency for v in rows})!=1 or any(a.due>=b.due for a,b in zip(rows,rows[1:])) or sum(v.amount_minor for v in rows)>10**15: raise ValueError('Inconsistent schedule')
    return rows

def schedule_total(schedule):
    return sum(v.amount_minor for v in validate_schedule(schedule))

def schedule_due_rows(schedule,as_of):
    if type(as_of) is not date: raise ValueError('Invalid date')
    return tuple(v for v in validate_schedule(schedule) if v.due<=as_of)

def schedule_future_rows(schedule,as_of):
    if type(as_of) is not date: raise ValueError('Invalid date')
    return tuple(v for v in validate_schedule(schedule) if v.due>as_of)

def schedule_next_due(schedule,as_of):
    return next(iter(schedule_future_rows(schedule,as_of)),None)

def schedule_payment_allocation(schedule,paid_minor):
    rows=validate_schedule(schedule)
    if type(paid_minor) is not int or not 0<=paid_minor<=schedule_total(rows): raise ValueError('Invalid paid amount')
    remaining=paid_minor;result={}
    for row in rows:
        paid=min(row.amount_minor,remaining);remaining-=paid;result[row.sequence]={'paid_minor':paid,'outstanding_minor':row.amount_minor-paid}
    return result

def schedule_unpaid_rows(schedule,paid_minor):
    rows=validate_schedule(schedule);parts=schedule_payment_allocation(rows,paid_minor)
    return tuple(v for v in rows if parts[v.sequence]['outstanding_minor'])

def schedule_overdue_minor(schedule,paid_minor,as_of):
    if type(as_of) is not date: raise ValueError('Invalid date')
    rows=validate_schedule(schedule);parts=schedule_payment_allocation(rows,paid_minor)
    return sum(parts[v.sequence]['outstanding_minor'] for v in rows if v.due<as_of)

def schedule_document(schedule):
    return [{'sequence':v.sequence,'due':v.due.isoformat(),'amount_minor':v.amount_minor,'currency':v.currency} for v in validate_schedule(schedule)]

def schedule_from_document(document):
    if not isinstance(document,list) or not 1<=len(document)<=120 or any(not isinstance(v,dict) or set(v)!={'sequence','due','amount_minor','currency'} for v in document): raise ValueError('Invalid document')
    return validate_schedule(Installment(v['sequence'],date.fromisoformat(v['due']),v['amount_minor'],v['currency']) for v in document)

def installment_payment_inventory(payments,*,maximum=1000):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=10000:raise ValueError("Invalid payment budget")
    rows=tuple(islice(payments,maximum+1))
    if len(rows)>maximum:raise ValueError("Payment budget exceeded")
    result={}
    for row in rows:
        if not isinstance(row,dict) or set(row)!={"id","amount_minor","currency","date","state"} or not isinstance(row["id"],str) or not row["id"] or row["id"] in result or type(row["amount_minor"]) is not int or not 1<=row["amount_minor"]<=10**15 or not isinstance(row["currency"],str) or type(row["date"]) is not date or row["state"] not in ("settled","pending","reversed"):
            raise ValueError("Invalid payment record")
        result[row["id"]]=dict(row)
    return result

def installment_payment_totals(schedule,payments,as_of):
    rows=validate_schedule(schedule)
    if type(as_of) is not date:raise TypeError("Expected date")
    totals=dict.fromkeys(("settled","pending","reversed"),0)
    for payment in installment_payment_inventory(payments).values():
        if payment["currency"]!=rows[0].currency:raise ValueError("Currency mismatch")
        if payment["date"]<=as_of:totals[payment["state"]]+=payment["amount_minor"]
    if totals["settled"]>schedule_total(rows):raise ValueError("Payment exceeds schedule")
    return totals

def installment_payment_report(schedule,payments,as_of):
    rows=validate_schedule(schedule);totals=installment_payment_totals(rows,payments,as_of)
    return {**installment_balance(rows,totals["settled"],as_of),"pending_minor":totals["pending"],"reversed_minor":totals["reversed"]}

def installment_statement(schedule,payments,as_of):
    rows=validate_schedule(schedule);totals=installment_payment_totals(rows,payments,as_of)
    allocation=schedule_payment_allocation(rows,totals["settled"])
    return tuple({"sequence":row.sequence,"due":row.due,"amount_minor":row.amount_minor,**allocation[row.sequence]} for row in rows)

def installment_aging(schedule,payments,as_of):
    result={"current":0,"1_30":0,"31_60":0,"61_plus":0}
    for row in installment_statement(schedule,payments,as_of):
        days=(as_of-row["due"]).days
        key="current" if days<=0 else "1_30" if days<=30 else "31_60" if days<=60 else "61_plus"
        result[key]+=row["outstanding_minor"]
    return result

def installment_payment_transition(previous,current):
    a=next(iter(installment_payment_inventory([previous]).values()))
    b=next(iter(installment_payment_inventory([current]).values()))
    if any(a[k]!=b[k] for k in ("id","amount_minor","currency","date")):raise ValueError("Payment identity changed")
    if a["state"]!=b["state"] and b["state"] not in {"pending":{"settled","reversed"},"settled":{"reversed"},"reversed":set()}[a["state"]]:
        raise ValueError("Invalid payment transition")
    return b

def installment_payment_reconcile(previous,current):
    a,b=map(installment_payment_inventory,(previous,current))
    if not a.keys()<=b.keys():raise ValueError("Payment record removed")
    for key in a:installment_payment_transition(a[key],b[key])
    return tuple(b.values())

def installment_payment_admission(schedule,payments,request,as_of):
    rows=validate_schedule(schedule);inventory=installment_payment_inventory(payments)
    proposed=next(iter(installment_payment_inventory([request]).values()))
    if proposed["id"] in inventory or proposed["state"]!="pending" or proposed["date"]>as_of:raise ValueError("Invalid reservation")
    report=installment_payment_report(rows,[*inventory.values(),proposed],as_of)
    if report["pending_minor"]>report["outstanding_minor"]:raise ValueError("Payment reservation exceeds balance")
    return report

def installment_next_unpaid(schedule,payments,as_of):
    return next((row for row in installment_statement(schedule,payments,as_of) if row["outstanding_minor"]),None)

def installment_require_paid(schedule,payments,as_of):
    report=installment_payment_report(schedule,payments,as_of)
    if report["outstanding_minor"]:raise RuntimeError("Installments outstanding")
    return report

def installment_remaining_schedule(schedule,paid_minor):
    rows=validate_schedule(schedule);parts=schedule_payment_allocation(rows,paid_minor)
    return tuple(Installment(i+1,row.due,parts[row.sequence]["outstanding_minor"],row.currency) for i,row in enumerate(r for r in rows if parts[r.sequence]["outstanding_minor"]))

def installment_reschedule(schedule,paid_minor,first_due,count,*,interval_months=1,minimum_minor=1):
    rows=validate_schedule(schedule);parts=schedule_payment_allocation(rows,paid_minor)
    remaining=sum(v["outstanding_minor"] for v in parts.values())
    if not remaining:raise ValueError("Schedule already paid")
    return installment_schedule(remaining,rows[0].currency,first_due,count,interval_months=interval_months,minimum_minor=minimum_minor)

def installment_amendment_preview(schedule,paid_minor,first_due,count,**options):
    rows=validate_schedule(schedule);replacement=installment_reschedule(rows,paid_minor,first_due,count,**options)
    return {"original":schedule_document(rows),"paid_minor":paid_minor,"replacement":schedule_document(replacement)}

def installment_amendment_digest(preview):
    import hashlib,json
    return hashlib.sha256(json.dumps(preview,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def installment_amendment_confirm(schedule,paid_minor,first_due,count,expected,**options):
    import hmac
    preview=installment_amendment_preview(schedule,paid_minor,first_due,count,**options)
    if not isinstance(expected,str) or not expected.isascii() or not hmac.compare_digest(installment_amendment_digest(preview),expected):raise ValueError("Amendment changed")
    return schedule_from_document(preview["replacement"])

def installment_amendment_authorized(schedule,paid_minor,first_due,count,*,actor,authorize,**options):
    from .orm_tools import sync_call
    preview=installment_amendment_preview(schedule,paid_minor,first_due,count,**options)
    from copy import deepcopy
    if actor is None or not callable(authorize) or sync_call(authorize,actor,deepcopy(preview)) is not True:raise PermissionError("Amendment denied")
    return preview

def installment_amendment_comparison(preview):
    old,new=map(schedule_from_document,(preview["original"],preview["replacement"]))
    remaining=schedule_total(old)-preview["paid_minor"]
    if remaining!=schedule_total(new) or old[0].currency!=new[0].currency:raise ValueError("Amendment imbalance")
    return {"remaining_minor":remaining,"old_last_due":old[-1].due,"new_last_due":new[-1].due,"new_count":len(new)}

def installment_payment_preview(schedule,paid_minor,additional_minor,as_of):
    if type(additional_minor) is not int or additional_minor<1:raise ValueError("Invalid payment")
    rows=validate_schedule(schedule)
    before=installment_balance(rows,paid_minor,as_of);after=installment_balance(rows,paid_minor+additional_minor,as_of)
    return {"before":before,"after":after,"allocation":schedule_payment_allocation(rows,paid_minor+additional_minor)}

def installment_due_through(schedule,paid_minor,start,end):
    if type(start) is not date or type(end) is not date or start>end:raise ValueError("Invalid period")
    rows=validate_schedule(schedule);parts=schedule_payment_allocation(rows,paid_minor)
    return sum(parts[r.sequence]["outstanding_minor"] for r in rows if start<=r.due<=end)

def installment_amendment_service(authorize):
    if not callable(authorize):raise TypeError("Expected policy")
    return lambda actor,schedule,paid,first,count:installment_amendment_authorized(schedule,paid,first,count,actor=actor,authorize=authorize)

def installment_payment_documents(payments):
    return tuple({**v,'date':v['date'].isoformat()} for v in installment_payment_inventory(payments).values())

def installment_payment_restore(documents):
    from itertools import islice
    rows=tuple(islice(documents,1001))
    if len(rows)>1000 or any(not isinstance(v,dict) or not isinstance(v.get('date'),str) for v in rows):raise ValueError('Invalid documents')
    return tuple(installment_payment_inventory(({**v,'date':date.fromisoformat(v['date'])} for v in rows)).values())

def installment_payment_window(payments,start,end):
    if type(start) is not date or type(end) is not date or start>end:raise ValueError('Invalid window')
    return tuple(v for v in installment_payment_inventory(payments).values() if start<=v['date']<=end)

def installment_payment_allocation_journal(schedule,payments,as_of):
    rows=validate_schedule(schedule);installment_payment_totals(rows,payments,as_of);inventory=installment_payment_inventory(payments)
    remaining={v.sequence:v.amount_minor for v in rows};journal=[]
    for p in sorted(inventory.values(),key=lambda v:(v['date'],v['id'])):
        if p['state']!='settled' or p['date']>as_of:continue
        amount=p['amount_minor']
        for seq in remaining:
            used=min(amount,remaining[seq])
            if used:journal.append({'payment':p['id'],'sequence':seq,'amount_minor':used});remaining[seq]-=used;amount-=used
            if not amount:break
    return tuple(journal)

def installment_payment_receipt(schedule,payments,identity,as_of):
    inventory=installment_payment_inventory(payments)
    if identity not in inventory:raise LookupError('Payment unavailable')
    rows=installment_payment_allocation_journal(schedule,inventory.values(),as_of)
    return {'payment':dict(inventory[identity]),'allocations':tuple(v for v in rows if v['payment']==identity)}

def installment_payment_reversal_preview(schedule,payments,identity,as_of):
    inventory=installment_payment_inventory(payments);row=inventory.get(identity)
    if row is None or row['state']!='settled' or row['date']>as_of:raise ValueError('Payment not reversible')
    before=installment_payment_report(schedule,inventory.values(),as_of);inventory[identity]=installment_payment_transition(row,{**row,'state':'reversed'});after=installment_payment_report(schedule,inventory.values(),as_of)
    return {'before':before,'after':after,'increase_minor':after['outstanding_minor']-before['outstanding_minor']}

def installment_payment_available(schedule,payments,as_of):
    r=installment_payment_report(schedule,payments,as_of)
    return max(0,r['outstanding_minor']-r['pending_minor'])

def installment_payment_statement_totals(schedule,payments,as_of):
    rows=installment_statement(schedule,payments,as_of)
    return {k:sum(v[k] for v in rows) for k in ('amount_minor','paid_minor','outstanding_minor')}

def installment_payment_require_currency(schedule,payments):
    rows=validate_schedule(schedule);inventory=installment_payment_inventory(payments)
    if any(v['currency']!=rows[0].currency for v in inventory.values()):raise ValueError('Currency mismatch')
    return tuple(inventory.values())

def installment_payment_require_capacity(schedule,payments,amount,as_of):
    if type(amount) is not int or amount<1 or amount>installment_payment_available(schedule,payments,as_of):raise ValueError('Insufficient payment capacity')
    return amount
