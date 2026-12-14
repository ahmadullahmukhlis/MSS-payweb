"""Read a sanitized refund tied to an authorized customer payment."""
from .billing_advanced import StripeBilling,identifier,summary,BillingError

def refund_detail(billing,principal,customer,payment,refund):
    if not isinstance(billing,StripeBilling):raise TypeError("StripeBilling required")
    billing._permit(principal,customer,"refund_detail")
    identifier(payment,"pi");identifier(refund,"re")
    billing._owned("/payment_intents",payment,"pi",customer)
    row=billing._call("GET","/refunds/"+refund)
    if row.get("id")!=refund or row.get("payment_intent")!=payment:
        raise PermissionError("Refund ownership mismatch")
    if type(row.get("amount")) is not int or row["amount"]<0:raise BillingError("Invalid refund amount")
    return summary(row,billing.REFUND_FIELDS)
