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
