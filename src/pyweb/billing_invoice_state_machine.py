from sqlalchemy import String,Integer,update
from sqlalchemy.orm import Mapped,mapped_column
from .database import Model
class InvoiceLifecycle(Model):
    __tablename__="pyweb_invoice_lifecycle"
    identity:Mapped[str]=mapped_column(String(160),primary_key=True)
    status:Mapped[str]=mapped_column(String(20))
    revision:Mapped[int]=mapped_column(Integer)
_ALLOWED={"draft":{"open","void"},"open":{"paid","void","uncollectible"},"uncollectible":{"paid","void"},"paid":set(),"void":set()}
def _identity(value):
    if not isinstance(value,str) or not 1<=len(value)<=160 or not value.strip() or any(ord(c)<32 or ord(c)==127 for c in value): raise ValueError("Invalid invoice identity")
class InvoiceStates:
    def __init__(self,db): self.db=db
    def create(self,identity):
        _identity(identity)
        with self.db.transaction() as s: s.add(InvoiceLifecycle(identity=identity,status="draft",revision=0))
    def transition(self,identity,expected,target,revision):
        _identity(identity)
        if not isinstance(expected,str) or not isinstance(target,str) or target not in _ALLOWED.get(expected,set()) or type(revision) is not int or not 0<=revision<2**31-1: raise ValueError("Invalid invoice transition")
        with self.db.transaction() as s:
            return s.execute(update(InvoiceLifecycle).where(InvoiceLifecycle.identity==identity,InvoiceLifecycle.status==expected,InvoiceLifecycle.revision==revision).values(status=target,revision=revision+1)).rowcount==1
    def get(self,identity):
        _identity(identity)
        with self.db.transaction() as s:
            row=s.get(InvoiceLifecycle,identity)
            return None if row is None else (row.status,row.revision)

    @staticmethod
    def known_states():
        return tuple(sorted(_ALLOWED))

    @staticmethod
    def allowed_targets(status):
        if status not in _ALLOWED:raise ValueError("Unknown invoice state")
        return tuple(sorted(_ALLOWED[status]))

    def can_transition(self,status,target):
        return target in self.allowed_targets(status)

    def is_terminal(self,status):
        return not self.allowed_targets(status)

    def state_report(self,identity):
        state=self.get(identity)
        if state is None:return None
        status,revision=state
        return {"identity":identity,"status":status,"revision":revision,"targets":self.allowed_targets(status),"terminal":self.is_terminal(status)}

    def require_state(self,identity):
        state=self.get(identity)
        if state is None:raise LookupError("Invoice unavailable")
        return state

    def plan_transition(self,identity,target):
        status,revision=self.require_state(identity)
        if not self.can_transition(status,target):raise ValueError("Invalid invoice transition")
        return {"identity":identity,"expected":status,"target":target,"revision":revision}

    def apply_transition(self,plan):
        if not isinstance(plan,dict) or set(plan)!={"identity","expected","target","revision"} or not isinstance(plan["identity"],str) or not 1<=len(plan["identity"])<=160 or not self.can_transition(plan["expected"],plan["target"]) or type(plan["revision"]) is not int or plan["revision"]<0:raise ValueError("Invalid transition plan")
        return self.transition(**plan)

    def transition_or_conflict(self,plan):
        if not self.apply_transition(plan):raise RuntimeError("Invoice revision conflict")
        return {"status":plan["target"],"revision":plan["revision"]+1}

    def matches_revision(self,identity,status,revision):
        if status not in _ALLOWED or type(revision) is not int or revision<0:raise ValueError("Invalid invoice revision")
        return self.get(identity)==(status,revision)


    def apply_batch(self,plans):
        if not isinstance(plans,(list,tuple)) or not 1<=len(plans)<=100:raise ValueError("Invalid invoice batch")
        seen=set()
        for plan in plans:
            if not isinstance(plan,dict) or set(plan)!={"identity","expected","target","revision"}:raise ValueError("Invalid transition plan")
            _identity(plan["identity"])
            if plan["identity"] in seen or not isinstance(plan["expected"],str) or not isinstance(plan["target"],str) or not self.can_transition(plan["expected"],plan["target"]) or type(plan["revision"]) is not int or not 0<=plan["revision"]<2**31-1:raise ValueError("Invalid transition plan")
            seen.add(plan["identity"])
        with self.db.transaction() as session:
            for plan in plans:
                changed=session.execute(update(InvoiceLifecycle).where(InvoiceLifecycle.identity==plan["identity"],InvoiceLifecycle.status==plan["expected"],InvoiceLifecycle.revision==plan["revision"]).values(status=plan["target"],revision=plan["revision"]+1)).rowcount
                if changed!=1:raise RuntimeError("Invoice revision conflict")
        return len(plans)
