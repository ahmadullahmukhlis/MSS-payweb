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
