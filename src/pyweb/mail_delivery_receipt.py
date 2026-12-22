from dataclasses import dataclass
from datetime import datetime,timezone
@dataclass(frozen=True)
class DeliveryReceipt:
    message_id:str
    accepted:tuple
    refused:tuple
    recorded_at:datetime
    def __post_init__(self):
        if not isinstance(self.message_id,str) or not self.message_id or self.recorded_at.utcoffset() is None: raise ValueError("Invalid receipt")
        for group in (self.accepted,self.refused):
            if not isinstance(group,tuple) or any(not isinstance(v,str) or not v for v in group) or len(set(group))!=len(group): raise ValueError("Invalid recipients")
        if set(self.accepted)&set(self.refused): raise ValueError("Conflicting recipients")
    @property
    def complete(self): return bool(self.accepted) and not self.refused
    @property
    def partial(self): return bool(self.accepted and self.refused)
    def as_dict(self):
        return {"message_id":self.message_id,"accepted_count":len(self.accepted),"refused_count":len(self.refused),"recorded_at":self.recorded_at.astimezone(timezone.utc).isoformat()}

    @property
    def outcome(self):
        if self.complete:return "accepted"
        if self.partial:return "partial"
        if self.refused:return "refused"
        return "empty"

    @property
    def recipient_count(self):
        return len(self.accepted)+len(self.refused)

    def accepted_count(self):
        return len(self.accepted)

    def refused_count(self):
        return len(self.refused)

    def acceptance_ratio(self):
        return len(self.accepted)/self.recipient_count if self.recipient_count else None

    def status_for(self,recipient):
        if not isinstance(recipient,str) or not recipient: raise ValueError('Invalid recipient')
        return 'accepted' if recipient in self.accepted else 'refused' if recipient in self.refused else 'unknown'

    def require_complete(self):
        if not self.complete: raise RuntimeError('Incomplete delivery')
        return self

    def retry_recipients(self):
        return self.refused

    def merge_retry(self,other):
        if not isinstance(other,DeliveryReceipt) or other.message_id!=self.message_id or other.recorded_at.astimezone(timezone.utc)<self.recorded_at.astimezone(timezone.utc) or not set((*other.accepted,*other.refused))<=set(self.refused): raise ValueError('Invalid retry receipt')
        return DeliveryReceipt(self.message_id,(*self.accepted,*other.accepted),tuple(v for v in self.refused if v not in other.accepted),other.recorded_at)

    def select(self,recipients):
        if not isinstance(recipients,(tuple,list)) or len(recipients)>1000 or any(not isinstance(v,str) for v in recipients): raise ValueError('Invalid recipient selection')
        return DeliveryReceipt(self.message_id,tuple(v for v in self.accepted if v in recipients),tuple(v for v in self.refused if v in recipients),self.recorded_at)

    def to_document(self):
        return {'message_id':self.message_id,'accepted':list(self.accepted),'refused':list(self.refused),'recorded_at':self.recorded_at.astimezone(timezone.utc).isoformat()}

    @classmethod
    def from_document(cls,value):
        if not isinstance(value,dict) or set(value)!={'message_id','accepted','refused','recorded_at'} or not isinstance(value['recorded_at'],str) or len(value['recorded_at'])>64 or any(not isinstance(value[k],(tuple,list)) or len(value[k])>1000 for k in ('accepted','refused')): raise ValueError('Invalid receipt document')
        return cls(value['message_id'],tuple(value['accepted']),tuple(value['refused']),datetime.fromisoformat(value['recorded_at']))


def receipt_inventory(receipts,*,max_items=1000):
    from itertools import islice
    if type(max_items) is not int or not 1<=max_items<=10000:raise ValueError('Invalid receipt budget')
    rows=tuple(islice(receipts,max_items+1))
    if len(rows)>max_items or any(not isinstance(r,DeliveryReceipt) for r in rows):raise ValueError('Invalid receipt inventory')
    return rows


def receipt_outcomes(receipts,**limits):
    from collections import Counter
    return dict(sorted(Counter(r.outcome for r in receipt_inventory(receipts,**limits)).items()))


def receipt_totals(receipts,**limits):
    rows=receipt_inventory(receipts,**limits)
    return {'messages':len(rows),'accepted':sum(len(r.accepted) for r in rows),'refused':sum(len(r.refused) for r in rows)}


def receipt_acceptance_ratio(receipts,**limits):
    totals=receipt_totals(receipts,**limits);total=totals['accepted']+totals['refused']
    return totals['accepted']/total if total else None


def receipt_group_by_message(receipts,**limits):
    groups={}
    for r in receipt_inventory(receipts,**limits):groups.setdefault(r.message_id,[]).append(r)
    return {k:tuple(sorted(v,key=lambda r:r.recorded_at)) for k,v in groups.items()}


def receipt_merge_retries(receipts,**limits):
    groups=receipt_group_by_message(receipts,**limits);result={}
    for k,rows in groups.items():
        merged=rows[0]
        for r in rows[1:]:merged=merged.merge_retry(r)
        result[k]=merged
    return result


def receipt_retry_plan(receipts,**limits):
    return {k:r.refused for k,r in receipt_merge_retries(receipts,**limits).items() if r.refused}


def receipt_public_report(receipts,**limits):
    rows=tuple(receipt_merge_retries(receipts,**limits).values())
    return {'totals':receipt_totals(rows,**limits),'outcomes':receipt_outcomes(rows,**limits)}


def receipt_incomplete_ids(receipts,**limits):
    return tuple(k for k,r in receipt_merge_retries(receipts,**limits).items() if not r.complete)


def require_receipt_batch_complete(receipts,**limits):
    rows=receipt_merge_retries(receipts,**limits)
    if any(not r.complete for r in rows.values()):raise RuntimeError('Incomplete delivery batch')
    return rows

def receipt_require_recipients(receipt,expected):
    if not isinstance(receipt,DeliveryReceipt) or not isinstance(expected,(tuple,list)) or len(expected)>1000 or any(not isinstance(v,str) or not v for v in expected) or len(set(expected))!=len(expected): raise ValueError('Invalid recipient inventory')
    if set(expected)!=set((*receipt.accepted,*receipt.refused)): raise ValueError('Recipient mismatch')
    return receipt

def receipt_attempt_chain(receipts,**limits):
    rows=receipt_inventory(receipts,**limits)
    if not rows: raise ValueError('Empty receipt chain')
    merged=rows[0];result=[merged]
    for row in rows[1:]:
        if row.recorded_at<=merged.recorded_at: raise ValueError('Nonadvancing receipt time')
        merged=merged.merge_retry(row);result.append(merged)
    return tuple(result)

def receipt_chain_report(receipts,**limits):
    rows=receipt_attempt_chain(receipts,**limits);final=rows[-1]
    return {'attempts':len(rows),'complete':final.complete,'accepted':len(final.accepted),'remaining':len(final.refused),'elapsed_seconds':(final.recorded_at-rows[0].recorded_at).total_seconds()}

def receipt_attempt_budget(receipts,*,maximum=3,**limits):
    if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError('Invalid attempt budget')
    rows=receipt_attempt_chain(receipts,**limits)
    return {'remaining':max(0,maximum-len(rows)),'retry_allowed':len(rows)<maximum and bool(rows[-1].refused)}

def receipt_retry_candidates(receipts,*,maximum=3,**limits):
    rows=receipt_inventory(receipts,**limits);result={}
    for k,group in receipt_group_by_message(rows,**limits).items():
        if receipt_attempt_budget(group,maximum=maximum,**limits)['retry_allowed']: result[k]=receipt_attempt_chain(group,**limits)[-1].refused
    return result

def receipt_reconcile(receipts,expected,**limits):
    rows=receipt_merge_retries(receipts,**limits)
    if not isinstance(expected,dict) or rows.keys()!=expected.keys(): raise ValueError('Message inventory mismatch')
    return {k:receipt_require_recipients(v,expected[k]) for k,v in rows.items()}

def receipt_reconciliation_report(receipts,expected,**limits):
    rows=receipt_reconcile(receipts,expected,**limits)
    return {'totals':receipt_totals(rows.values(),**limits),'incomplete':tuple(k for k,v in rows.items() if not v.complete)}

def receipt_require_reconciled(receipts,expected,**limits):
    rows=receipt_reconcile(receipts,expected,**limits)
    if any(not v.complete for v in rows.values()): raise RuntimeError('Incomplete delivery')
    return rows

def receipt_retry_delta(before,after):
    if not isinstance(before,DeliveryReceipt) or not isinstance(after,DeliveryReceipt): raise TypeError('Expected receipts')
    merged=before.merge_retry(after)
    return {'newly_accepted':len(merged.accepted)-len(before.accepted),'remaining':len(merged.refused)}

def receipt_retry_authorized(receipts,*,actor,authorize,maximum=3,**limits):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize): raise PermissionError('Retry denied')
    rows=receipt_retry_candidates(receipts,maximum=maximum,**limits)
    if any(sync_call(authorize,actor,k,v) is not True for k,v in rows.items()): raise PermissionError('Retry denied')
    return rows


def receipt_expected_recipients(recipients):
    from itertools import islice
    if isinstance(recipients,(str,bytes)):raise ValueError("Expected recipients")
    rows=tuple(islice(recipients,1001))
    if not rows or len(rows)>1000 or any(not isinstance(v,str) or not v for v in rows) or len(set(rows))!=len(rows):raise ValueError("Invalid recipients")
    return rows

def receipt_reconcile_recipient_inventory(receipt,recipients):
    expected=receipt_expected_recipients(recipients);actual=set((*receipt.accepted,*receipt.refused))
    return {"missing":tuple(k for k in expected if k not in actual),"unexpected":tuple(k for k in (*receipt.accepted,*receipt.refused) if k not in expected),"refused":tuple(k for k in expected if k in receipt.refused)}

def receipt_require_expected(receipt,recipients):
    report=receipt_reconcile_recipient_inventory(receipt,recipients)
    if report["missing"] or report["unexpected"]:raise ValueError("Receipt inventory mismatch")
    return receipt

def receipt_reconcile_batch(receipts,expected):
    rows=receipt_merge_retries(receipts)
    if not isinstance(expected,dict) or len(expected)>1000:raise ValueError("Invalid expected messages")
    if not rows.keys()<=expected.keys():raise ValueError("Unexpected message")
    return {k:receipt_reconcile_recipient_inventory(rows[k],v) if k in rows else {"missing":receipt_expected_recipients(v),"unexpected":(),"refused":()} for k,v in expected.items()}

def receipt_reconcile_totals(report):
    return {k:sum(len(r[k]) for r in report.values()) for k in ("missing","unexpected","refused")}

def receipt_require_inventory_reconciled(receipts,expected):
    report=receipt_reconcile_batch(receipts,expected)
    if any(receipt_reconcile_totals(report).values()):raise RuntimeError("Delivery reconciliation incomplete")
    return report

def receipt_retry_unresolved(receipts,expected):
    report=receipt_reconcile_batch(receipts,expected)
    if any(v["unexpected"] for v in report.values()):raise ValueError("Unexpected recipients")
    return {k:(*v["missing"],*v["refused"]) for k,v in report.items() if v["missing"] or v["refused"]}

def receipt_time_window(receipts,start,end):
    if start.utcoffset() is None or end.utcoffset() is None or start>end:raise ValueError("Invalid time window")
    return tuple(r for r in receipt_inventory(receipts) if start<=r.recorded_at<end)

def receipt_retry_age(receipts,now):
    if now.utcoffset() is None:raise ValueError("Timezone required")
    rows=receipt_merge_retries(receipts)
    if any(r.recorded_at>now for r in rows.values()):raise ValueError("Future receipt")
    return {k:(now-r.recorded_at).total_seconds() for k,r in rows.items() if r.refused}

def receipt_reconcile_authorized(receipts,expected,*,actor,authorize):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,k) is not True for k in expected):raise PermissionError("Receipt denied")
    return receipt_reconcile_batch(receipts,expected)
