"""Customer-authorized Stripe invoice lifecycle with explicit transition policies."""
from .billing_advanced import StripeBilling, BillingError, summary

class InvoiceBilling(StripeBilling):
    def transition(self, principal, customer, invoice, action, *, request_id):
        allowed = {"finalize": ("draft", "open"), "void": ("open", "void"),
                   "mark_uncollectible": ("open", "uncollectible")}
        if action not in allowed:
            raise ValueError("Unknown invoice transition")
        self._permit(principal, customer, "invoice:" + action)
        key = self._key(customer, "invoice:" + action, request_id)
        current = self._owned("/invoices", invoice, "in", customer)
        initial, target = allowed[action]
        if current.get("status") == target:
            return summary(current, self.INVOICE_FIELDS)
        if current.get("status") != initial:
            raise ValueError("Invoice transition not permitted")
        data = {"auto_advance": "false"} if action == "finalize" else None
        result = self._call("POST", "/invoices/" + invoice + "/" + action, data=data, key=key)
        if result.get("id") != invoice or result.get("customer") != customer or result.get("status") != target:
            raise BillingError("Unexpected invoice transition result")
        return summary(result, self.INVOICE_FIELDS)
