"""Explicit draft invoicing; creation never automatically charges a customer."""
import re
from .billing_invoice_transitions import InvoiceBilling
from .billing_advanced import BillingError,identifier,positive,summary

class DraftInvoices(InvoiceBilling):
    ITEM_FIELDS=("id","amount","currency","quantity","description","invoice")

    def __init__(self,*args,prices=None,currencies=("usd",),**kwargs):
        super().__init__(*args,**kwargs)
        self.prices={name:identifier(value,"price") for name,value in (prices or {}).items()}
        self.currencies=frozenset(currencies)
        if not self.currencies or any(not isinstance(c,str) or not re.fullmatch(r"[a-z]{3}",c) for c in self.currencies):
            raise ValueError("Invalid currency catalog")

    def create_draft(self,principal,customer,*,currency,request_id,days_until_due=None):
        self._permit(principal,customer,"invoice:create")
        if currency not in self.currencies:raise ValueError("Unsupported currency")
        data={"customer":customer,"currency":currency,"auto_advance":"false",
              "pending_invoice_items_behavior":"exclude","collection_method":"charge_automatically"}
        if days_until_due is not None:
            positive(days_until_due,90)
            data.update(collection_method="send_invoice",days_until_due=days_until_due)
        row=self._call("POST","/invoices",data=data,key=self._key(customer,"invoice:create",request_id))
        identifier(row.get("id"),"in")
        if row.get("customer")!=customer or row.get("currency")!=currency or row.get("status")!="draft" or row.get("auto_advance") is not False:
            raise BillingError("Unexpected draft invoice")
        return summary(row,self.INVOICE_FIELDS)

    def _draft(self,customer,invoice):
        row=self._owned("/invoices",invoice,"in",customer)
        if row.get("status")!="draft":raise ValueError("Expected draft invoice")
        return row

    def add_price(self,principal,customer,invoice,plan,*,quantity=1,request_id):
        self._permit(principal,customer,"invoice:add_price")
        if plan not in self.prices:raise ValueError("Price not approved")
        positive(quantity,10000)
        draft=self._draft(customer,invoice)
        price=self._call("GET","/prices/"+self.prices[plan])
        if price.get("id")!=self.prices[plan] or price.get("active") is not True or price.get("type")!="one_time" or price.get("currency")!=draft.get("currency") or price.get("currency") not in self.currencies:
            raise ValueError("Expected active one-time price in invoice currency")
        row=self._call("POST","/invoiceitems",data={"customer":customer,"invoice":invoice,
              "price":self.prices[plan],"quantity":quantity},key=self._key(customer,"invoice:add_price:"+invoice,request_id))
        self._check_item(row,customer,invoice,draft["currency"])
        if row.get("quantity")!=quantity or not isinstance(row.get("price"),dict) or row["price"].get("id")!=self.prices[plan]:
            raise BillingError("Unexpected invoice price")
        return summary(row,self.ITEM_FIELDS)

    def add_amount(self,principal,customer,invoice,*,amount,currency,description,request_id):
        self._permit(principal,customer,"invoice:add_amount")
        positive(amount,99999999)
        if currency not in self.currencies or not isinstance(description,str) or not 1<=len(description)<=500 or any(ord(c)<32 or ord(c)==127 for c in description):
            raise ValueError("Invalid invoice item")
        draft=self._draft(customer,invoice)
        if draft.get("currency")!=currency:raise ValueError("Invoice currency mismatch")
        row=self._call("POST","/invoiceitems",data={"customer":customer,"invoice":invoice,"amount":amount,
              "currency":currency,"description":description},key=self._key(customer,"invoice:add_amount:"+invoice,request_id))
        self._check_item(row,customer,invoice,currency)
        if row.get("amount")!=amount:raise BillingError("Unexpected item amount")
        return summary(row,self.ITEM_FIELDS)

    @staticmethod
    def _check_item(row,customer,invoice,currency):
        identifier(row.get("id"),"ii")
        if row.get("customer")!=customer or row.get("invoice")!=invoice or row.get("currency")!=currency:
            raise BillingError("Unexpected invoice item")

    def items(self,principal,customer,invoice,*,limit=20,after=None):
        self._permit(principal,customer,"invoice:items")
        self._owned("/invoices",invoice,"in",customer)
        return self._page("/invoiceitems","ii",{"customer":customer,"invoice":invoice},limit,after,
            lambda row:row.get("customer")==customer and row.get("invoice")==invoice,self.ITEM_FIELDS)

    def send(self,principal,customer,invoice,*,request_id):
        self._permit(principal,customer,"invoice:send")
        row=self._owned("/invoices",invoice,"in",customer)
        if row.get("status")!="open" or row.get("collection_method")!="send_invoice":
            raise ValueError("Expected open manually collected invoice")
        result=self._call("POST","/invoices/"+invoice+"/send",key=self._key(customer,"invoice:send:"+invoice,request_id))
        if result.get("id")!=invoice or result.get("customer")!=customer:
            raise BillingError("Unexpected invoice response")
        return summary(result,self.INVOICE_FIELDS)

def validate_currency(currency):
    if not isinstance(currency,str) or not re.fullmatch(r"[a-z]{3}",currency):raise ValueError("Invalid currency")
    return currency

def validate_item(row,invoice,currency):
    identifier(invoice,"in");validate_currency(currency)
    if not isinstance(row,dict) or row.get("invoice")!=invoice or row.get("currency")!=currency or type(row.get("amount")) is not int or abs(row["amount"])>=2**63:raise ValueError("Invalid invoice item")
    identity=identifier(row.get("id"),"ii")
    quantity=row.get("quantity")
    if quantity is not None and (type(quantity) is not int or not 1<=quantity<=10000):raise ValueError("Invalid quantity")
    return {"id":identity,"amount":row["amount"],"currency":currency,"invoice":invoice,"quantity":quantity}

def validate_items(rows,invoice,currency):
    if not isinstance(rows,(list,tuple)) or len(rows)>1000:raise ValueError("Invalid items")
    identifier(invoice,"in");validate_currency(currency)
    items=tuple(validate_item(r,invoice,currency) for r in rows)
    if len({r["id"] for r in items})!=len(items):raise ValueError("Duplicate invoice item")
    return items

def item_totals(rows,invoice,currency):
    rows=validate_items(rows,invoice,currency)
    return {"count":len(rows),"currency":currency,"positive":sum(max(0,r["amount"]) for r in rows),"negative":sum(min(0,r["amount"]) for r in rows),"net":sum(r["amount"] for r in rows)}

def require_item_total(rows,invoice,currency,expected):
    if type(expected) is not int:raise ValueError("Invalid expected amount")
    report=item_totals(rows,invoice,currency)
    if report["net"]!=expected:raise ValueError("Invoice item total mismatch")
    return report

def item_changes(previous,current,invoice,currency):
    a,b=({r["id"]:r for r in validate_items(rows,invoice,currency)} for rows in (previous,current))
    return {"added":tuple(sorted(b.keys()-a.keys())),"removed":tuple(sorted(a.keys()-b.keys())),"changed":tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}

def invoice_item_report(rows,invoice,currency,*,expected=None):
    report=item_totals(rows,invoice,currency)
    if expected is not None and type(expected) is not int:raise ValueError("Invalid expected amount")
    return {**report,"expected":expected,"difference":None if expected is None else report["net"]-expected}

def require_item_budget(rows,invoice,currency,*,max_absolute):
    if type(max_absolute) is not int or max_absolute<0:raise ValueError("Invalid budget")
    report=item_totals(rows,invoice,currency)
    if report["positive"]-report["negative"]>max_absolute:raise ValueError("Item budget exceeded")
    return report

def item_amounts(rows,invoice,currency):
    return {r["id"]:r["amount"] for r in validate_items(rows,invoice,currency)}

def reconcile_draft_items(draft,rows,*,expected=None):
    if not isinstance(draft,dict) or draft.get("status")!="draft":raise ValueError("Expected draft invoice")
    return invoice_item_report(rows,draft["id"],draft["currency"],expected=expected)
