def _days(due, today):
    from datetime import date
    if type(due) is not date or type(today) is not date:
        raise ValueError("Expected dates")
    return (today-due).days

def overdue_days(due,today):
    return max(0,_days(due,today))

def is_overdue(due,today):
    return _days(due,today)>0

def days_until_due(due,today):
    return max(0,-_days(due,today))

def aging_bucket(due,today):
    n=overdue_days(due,today)
    return "current" if not n else "1-30" if n<=30 else "31-60" if n<=60 else "61-90" if n<=90 else "90+"

def overdue_balance(total,paid,due,today):
    if any(type(x) is not int or x<0 for x in (total,paid)):
        raise ValueError("Invalid balance")
    return max(0,total-paid) if is_overdue(due,today) else 0
