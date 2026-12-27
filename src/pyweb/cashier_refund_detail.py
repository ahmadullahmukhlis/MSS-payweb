"""Read a sanitized refund tied to an authorized customer payment."""
from .billing_advanced import StripeBilling,identifier,summary,BillingError

def refund_detail(billing,principal,customer,payment,refund):
    if not isinstance(billing,StripeBilling):raise TypeError("StripeBilling required")
    billing._permit(principal,customer,"refund_detail")
    identifier(payment,"pi");identifier(refund,"re")
    billing._owned("/payment_intents",payment,"pi",customer)
    row=billing._call("GET","/refunds/"+refund)
    if not isinstance(row,dict):raise BillingError('Invalid refund response')
    if row.get("id")!=refund or row.get("payment_intent")!=payment:
        raise PermissionError("Refund ownership mismatch")
    if type(row.get("amount")) is not int or row["amount"]<0:raise BillingError("Invalid refund amount")
    return refund_summary_checked(summary(row,billing.REFUND_FIELDS),payment=payment)

def refund_selection(refunds):
    if not isinstance(refunds,(tuple,list)) or not 1<=len(refunds)<=100 or any(not isinstance(v,str) for v in refunds) or len(set(refunds))!=len(refunds):raise ValueError('Invalid refund selection')
    return tuple(identifier(v,'re') for v in refunds)

def refund_summary_checked(row,*,payment=None):
    import re
    if not isinstance(row,dict) or set(row)!=set(StripeBilling.REFUND_FIELDS) or type(row['amount']) is not int or not 0<=row['amount']<2**63 or type(row['created']) is not int or not 0<=row['created']<2**63 or not isinstance(row['currency'],str) or not re.fullmatch(r'[a-z]{3}',row['currency']) or row['status'] not in ('pending','requires_action','succeeded','failed','canceled'):raise BillingError('Invalid refund summary')
    identifier(row['id'],'re');identifier(row['payment_intent'],'pi')
    if payment is not None and row['payment_intent']!=identifier(payment,'pi'):raise PermissionError('Refund payment mismatch')
    return dict(row)

def refund_detail_batch(billing,principal,customer,payment,refunds):
    if not isinstance(billing,StripeBilling):raise TypeError('StripeBilling required')
    ids=refund_selection(refunds);billing._permit(principal,customer,'refund_detail');identifier(payment,'pi');billing._owned('/payment_intents',payment,'pi',customer)
    result=[]
    for refund in ids:
        billing._permit(principal,customer,'refund_detail');record=billing._call('GET','/refunds/'+refund)
        if not isinstance(record,dict):raise BillingError('Invalid refund response')
        if record.get('id')!=refund or record.get('payment_intent')!=payment:raise PermissionError('Refund ownership mismatch')
        result.append(refund_summary_checked(summary(record,billing.REFUND_FIELDS),payment=payment))
    return tuple(result)

def refund_checked_inventory(rows):
    from itertools import islice
    if isinstance(rows,(str,bytes)):raise ValueError('Expected refund inventory')
    rows=tuple(islice(rows,101))
    if len(rows)>100:raise ValueError('Refund inventory exceeds budget')
    result={}
    for item in rows:
        record=refund_summary_checked(item)
        if record['id'] in result:raise ValueError('Duplicate refund')
        result[record['id']]=record
    return result

def refund_status_totals(rows):
    result={}
    for item in refund_checked_inventory(rows).values():
        currency=result.setdefault(item['currency'],{});currency[item['status']]=currency.get(item['status'],0)+item['amount']
    return result

def refund_successful_amount(rows,*,currency):
    import re
    if not isinstance(currency,str) or not re.fullmatch(r'[a-z]{3}',currency):raise ValueError('Invalid currency')
    records=refund_checked_inventory(rows)
    if any(r['currency']!=currency for r in records.values()):raise ValueError('Mixed currency inventory')
    return sum(r['amount'] for r in records.values() if r['status']=='succeeded')

def refund_payment_reconcile(payment,rows,*,currency,received_minor):
    identifier(payment,'pi')
    if type(received_minor) is not int or not 0<=received_minor<2**63:raise ValueError('Invalid received amount')
    records=refund_checked_inventory(rows)
    if any(r['payment_intent']!=payment for r in records.values()):raise PermissionError('Mixed payment inventory')
    amount=refund_successful_amount(records.values(),currency=currency)
    if amount>received_minor:raise ValueError('Refunds exceed received amount')
    return {'received_minor':received_minor,'refunded_minor':amount,'remaining_minor':received_minor-amount,'currency':currency}

def refund_inventory_changes(before,after):
    a,b=map(refund_checked_inventory,(before,after))
    return {'added':tuple(sorted(b.keys()-a.keys())),'removed':tuple(sorted(a.keys()-b.keys())),'changed':tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}

def refund_require_terminal(rows):
    records=refund_checked_inventory(rows)
    if any(r['status'] not in ('succeeded','failed','canceled') for r in records.values()):raise RuntimeError('Refund settlement incomplete')
    return tuple(records.values())

def refund_reconcile_customer(billing,principal,customer,payment,refunds):
    records=refund_detail_batch(billing,principal,customer,payment,refunds);billing._permit(principal,customer,'refund_detail');owned=billing._owned('/payment_intents',payment,'pi',customer)
    return refund_payment_reconcile(payment,records,currency=owned.get('currency'),received_minor=owned.get('amount_received'))


def refund_settlement_report(payment,rows,*,currency,received_minor):
    """Separate settled refunds from pending requests in minor currency units."""
    records=refund_checked_inventory(rows)
    report=refund_payment_reconcile(payment,records.values(),currency=currency,received_minor=received_minor)
    pending=sum(row["amount"] for row in records.values() if row["status"] in ("pending","requires_action"))
    terminal=sum(row["status"] in ("succeeded","failed","canceled") for row in records.values())
    return {**report,"pending_minor":pending,
            "unallocated_minor":max(0,report["remaining_minor"]-pending),
            "pending_exceeds_remaining":pending>report["remaining_minor"],
            "refund_count":len(records),"terminal_count":terminal,
            "settled":terminal==len(records)}
