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

TRANSITIONS={"finalize":("draft","open"),"void":("open","void"),"mark_uncollectible":("open","uncollectible")}
def invoice_transition_states(action):
    if not isinstance(action,str) or action not in TRANSITIONS:
        raise ValueError("Unknown invoice transition")
    return TRANSITIONS[action]

def invoice_available_actions(status):
    if status not in ("draft","open","paid","void","uncollectible"):
        raise ValueError("Invalid invoice status")
    return tuple(action for action,(source,target) in TRANSITIONS.items() if source==status)

def invoice_transition_decision(status,action):
    source,target=invoice_transition_states(action)
    invoice_available_actions(status)
    return {"allowed":status in (source,target),"already_applied":status==target,"source":source,"target":target}

def invoice_transition_preflight(billing,principal,customer,invoice,action):
    if not isinstance(billing,InvoiceBilling):
        raise TypeError("Invoice billing required")
    invoice_transition_states(action)
    billing._permit(principal,customer,"invoice:"+action)
    current=billing._owned("/invoices",invoice,"in",customer)
    return {"invoice":invoice,"customer":customer,"action":action,"status":current.get("status"),**invoice_transition_decision(current.get("status"),action)}

def invoice_require_transition(billing,principal,customer,invoice,action):
    report=invoice_transition_preflight(billing,principal,customer,invoice,action)
    if not report["allowed"]:
        raise ValueError("Invoice transition not permitted")
    return report

def invoice_transition_digest(report):
    import hashlib,json
    keys=("invoice","customer","action","status","source","target")
    if not isinstance(report,dict) or any(not isinstance(report.get(k),str) for k in keys):
        raise ValueError("Invalid transition plan")
    return hashlib.sha256(json.dumps({k:report[k] for k in keys},sort_keys=True,separators=(",",":")).encode()).hexdigest()

def invoice_review_plan(billing,principal,customer,invoice,action):
    report=invoice_require_transition(billing,principal,customer,invoice,action)
    return {"plan":report,"digest":invoice_transition_digest(report)}

def invoice_confirmed_transition(billing,principal,customer,invoice,action,*,request_id,expected_digest):
    import hmac
    report=invoice_review_plan(billing,principal,customer,invoice,action)
    if not isinstance(expected_digest,str) or not expected_digest.isascii() or not hmac.compare_digest(report["digest"],expected_digest):
        raise ValueError("Invoice plan changed")
    # The provider validates the transition again; this is not a remote CAS.
    return billing.transition(principal,customer,invoice,action,request_id=request_id)

def invoice_batch_preflight(billing,principal,customer,changes):
    if not isinstance(changes,(list,tuple)) or not 1<=len(changes)<=20 or any(not isinstance(v,(list,tuple)) or len(v)!=2 or not isinstance(v[0],str) for v in changes) or len({v[0] for v in changes})!=len(changes):
        raise ValueError("Invalid invoice batch")
    for _,action in changes: invoice_transition_states(action)
    return tuple(invoice_transition_preflight(billing,principal,customer,invoice,action) for invoice,action in changes)

def invoice_batch_report(billing,principal,customer,changes):
    rows=invoice_batch_preflight(billing,principal,customer,changes)
    return {"count":len(rows),"allowed":sum(r["allowed"] for r in rows),"blocked":tuple(r["invoice"] for r in rows if not r["allowed"]),"already_applied":tuple(r["invoice"] for r in rows if r["already_applied"])}
