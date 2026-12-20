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
