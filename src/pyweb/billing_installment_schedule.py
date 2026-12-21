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
