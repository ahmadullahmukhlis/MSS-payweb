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
