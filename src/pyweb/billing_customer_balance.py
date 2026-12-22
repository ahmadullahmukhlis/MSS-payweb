"""Stripe customer invoice credit balances, not cash wallets or payout balances."""
import re
from .billing_advanced import StripeBilling,BillingError,identifier,positive,summary

class CustomerBalances(StripeBilling):
    FIELDS=("id","amount","currency","ending_balance","created","type","description")
    def __init__(self,*args,currencies=("usd",),**kwargs):
        super().__init__(*args,**kwargs)
        self.currencies=frozenset(currencies)
        if not self.currencies or any(not isinstance(c,str) or not re.fullmatch(r"[a-z]{3}",c) for c in self.currencies):
            raise ValueError("Invalid currency catalog")

    def _currency(self,currency):
        if currency not in self.currencies:raise ValueError("Unsupported currency")
        return currency

    def balance(self,principal,customer):
        self._permit(principal,customer,"balance:read")
        row=self._call("GET","/customers/"+customer)
        if row.get("id")!=customer or row.get("deleted") is True or type(row.get("balance")) is not int:
            raise BillingError("Unexpected customer balance")
        currency=row.get("currency")
        if currency is not None:self._currency(currency)
        return {"customer":customer,"amount":row["balance"],"currency":currency}

    def transactions(self,principal,customer,*,limit=20,after=None):
        self._permit(principal,customer,"balance:list")
        return self._page("/customers/"+customer+"/balance_transactions","cbtxn",{},limit,after,
            lambda row:row.get("customer")==customer,self.FIELDS)

    def _adjust(self,principal,customer,amount,currency,description,request_id,action):
        self._permit(principal,customer,action)
        self._currency(currency)
        if not isinstance(description,str) or not 1<=len(description)<=500 or any(ord(c)<32 or ord(c)==127 for c in description):
            raise ValueError("Invalid adjustment description")
        row=self._call("POST","/customers/"+customer+"/balance_transactions",
            data={"amount":amount,"currency":currency,"description":description},
            key=self._key(customer,action,request_id))
        identifier(row.get("id"),"cbtxn")
        if row.get("customer")!=customer or row.get("currency")!=currency or row.get("amount")!=amount or row.get("type")!="adjustment" or type(row.get("ending_balance")) is not int:
            raise BillingError("Unexpected balance transaction")
        return summary(row,self.FIELDS)

    def credit(self,principal,customer,amount,*,currency,description,request_id):
        return self._adjust(principal,customer,-positive(amount,99999999),currency,description,request_id,"balance:credit")

    def debit(self,principal,customer,amount,*,currency,description,request_id):
        return self._adjust(principal,customer,positive(amount,99999999),currency,description,request_id,"balance:debit")

def validate_currency(currency):
    if not isinstance(currency,str) or not re.fullmatch(r"[a-z]{3}",currency):raise ValueError("Invalid currency")
    return currency

def validate_amount(amount):
    if type(amount) is not int or not -(2**63)<=amount<2**63:raise ValueError("Invalid minor amount")
    return amount

def balance_record(row):
    identity=identifier(row["id"],"cbtxn");currency=validate_currency(row["currency"])
    amount=validate_amount(row["amount"]);ending=validate_amount(row["ending_balance"])
    if type(row["created"]) is not int or row["created"]<0 or not isinstance(row["type"],str) or not row["type"]:raise ValueError("Invalid balance record")
    return {"id":identity,"currency":currency,"amount":amount,"ending_balance":ending,"created":row["created"],"type":row["type"]}

def opening_balance(row):
    row=balance_record(row)
    return validate_amount(row["ending_balance"]-row["amount"])

def validate_chain(rows,*,currency):
    validate_currency(currency)
    if not isinstance(rows,(tuple,list)) or len(rows)>1000:raise ValueError("Invalid balance chain")
    result=tuple(balance_record(r) for r in rows)
    if len({r["id"] for r in result})!=len(result) or any(r["currency"]!=currency for r in result):raise ValueError("Incompatible chain")
    if any(a["created"]>b["created"] or a["ending_balance"]!=opening_balance(b) for a,b in zip(result,result[1:])):raise ValueError("Balance chain discontinuity")
    return result

def chain_totals(rows,*,currency):
    rows=validate_chain(rows,currency=currency)
    return {"currency":currency,"count":len(rows),"credits":-sum(min(0,r["amount"]) for r in rows),"debits":sum(max(0,r["amount"]) for r in rows),"opening":opening_balance(rows[0]) if rows else None,"closing":rows[-1]["ending_balance"] if rows else None}

def balance_matches(balance,rows,*,currency):
    report=chain_totals(rows,currency=currency)
    if balance.get("currency")!=currency or not report["count"]:return False
    return validate_amount(balance["amount"])==report["closing"]

def require_balance_match(balance,rows,*,currency):
    if not balance_matches(balance,rows,currency=currency):raise ValueError("Balance does not reconcile")
    return chain_totals(rows,currency=currency)

def type_totals(rows,*,currency):
    from collections import defaultdict
    totals=defaultdict(int)
    for r in validate_chain(rows,currency=currency):totals[r["type"]]+=r["amount"]
    return dict(totals)

def reconciliation_report(balance,rows,*,currency):
    report=chain_totals(rows,currency=currency)
    return {**report,"matches":balance_matches(balance,rows,currency=currency),"by_type":type_totals(rows,currency=currency)}

def balance_chain_window(rows,*,currency,start,end):
    data=validate_chain(rows,currency=currency)
    if type(start) is not int or type(end) is not int or not 0<=start<=end:raise ValueError('Invalid window')
    return tuple(v for v in data if start<=v['created']<end)

def balance_chain_window_report(rows,*,currency,start,end):
    return chain_totals(balance_chain_window(rows,currency=currency,start=start,end=end),currency=currency)

def balance_chain_append(previous,new,*,currency):
    a,b=(validate_chain(v,currency=currency) for v in (previous,new))
    return validate_chain((*a,*b),currency=currency)

def balance_chain_checkpoint(rows,*,currency):
    import hashlib,json
    data=validate_chain(rows,currency=currency)
    return {'currency':currency,'count':len(data),'last_id':data[-1]['id'] if data else None,'closing':data[-1]['ending_balance'] if data else None,'digest':hashlib.sha256(json.dumps(data,sort_keys=True).encode()).hexdigest()}

def balance_chain_verify(rows,checkpoint,*,currency):
    if checkpoint!=balance_chain_checkpoint(rows,currency=currency):raise ValueError('Balance checkpoint mismatch')
    return validate_chain(rows,currency=currency)

def balance_chain_reconcile_extension(previous,current,*,currency):
    a,b=(validate_chain(v,currency=currency) for v in (previous,current))
    if b[:len(a)]!=a:raise ValueError('History changed')
    return b[len(a):]

def balance_chain_require_opening(rows,expected,*,currency):
    data=validate_chain(rows,currency=currency)
    if not data or opening_balance(data[0])!=validate_amount(expected):raise ValueError('Opening balance mismatch')
    return data

def balance_chain_require_closing(rows,expected,*,currency):
    data=validate_chain(rows,currency=currency)
    if not data or data[-1]['ending_balance']!=validate_amount(expected):raise ValueError('Closing balance mismatch')
    return data

def balance_chain_reconcile_statement(rows,*,currency,opening,closing):
    data=balance_chain_require_opening(rows,opening,currency=currency);balance_chain_require_closing(data,closing,currency=currency)
    return chain_totals(data,currency=currency)

def balance_chain_delta_report(previous,current,*,currency):
    extension=balance_chain_reconcile_extension(previous,current,currency=currency)
    return {'added':tuple(v['id'] for v in extension),'delta':sum(v['amount'] for v in extension),'statement':chain_totals(current,currency=currency)}
