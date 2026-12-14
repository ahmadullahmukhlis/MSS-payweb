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
