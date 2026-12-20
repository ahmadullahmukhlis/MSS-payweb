def _entries(entries):
    if not isinstance(entries,(list,tuple)) or len(entries)>10000:
        raise ValueError("Invalid entries")
    for side,amount in entries:
        if side not in ("debit","credit") or type(amount) is not int or not 0<=amount<2**63:
            raise ValueError("Invalid entry")
    return entries

def debit_total(entries):
    return sum(n for side,n in _entries(entries) if side=="debit")

def credit_total(entries):
    return sum(n for side,n in _entries(entries) if side=="credit")

def ledger_difference(entries):
    return debit_total(entries)-credit_total(entries)

def ledger_balanced(entries):
    return ledger_difference(entries)==0

def balancing_entry(entries):
    delta=ledger_difference(entries)
    return ("credit",delta) if delta>0 else ("debit",-delta) if delta<0 else None
