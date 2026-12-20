from datetime import date
from calendar import monthrange

def quarter_number(value):
    if type(value) is not date:
        raise ValueError("Expected date")
    return (value.month-1)//3+1

def quarter_start(value):
    return value.replace(month=(quarter_number(value)-1)*3+1,day=1)

def quarter_end(value):
    month=quarter_number(value)*3
    return value.replace(month=month,day=monthrange(value.year,month)[1])

def quarter_elapsed(value):
    return (value-quarter_start(value)).days

def quarter_remaining(value):
    return (quarter_end(value)-value).days
