from sqlalchemy import String,Integer,update,select,tuple_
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
        rows=self.invoice_batch_validate(plans)
        groups={}
        for row in rows:
            groups.setdefault(row["target"],[]).append((row["identity"],row["expected"],row["revision"]))
        with self.db.transaction() as session:
            for target,keys in groups.items():
                stmt=update(InvoiceLifecycle).where(tuple_(InvoiceLifecycle.identity,InvoiceLifecycle.status,
                    InvoiceLifecycle.revision).in_(keys)).values(status=target,revision=InvoiceLifecycle.revision+1)
                if session.execute(stmt.execution_options(synchronize_session=False)).rowcount!=len(keys):
                    raise RuntimeError("Invoice revision conflict")
        return len(rows)

    def invoice_transition_edges(self):
        return tuple((a,b) for a in self.known_states() for b in self.allowed_targets(a))

    def invoice_terminal_states(self):
        return tuple(a for a in self.known_states() if self.is_terminal(a))

    def invoice_predecessors(self,status):
        self.allowed_targets(status)
        return tuple(a for a in self.known_states() if self.can_transition(a,status))

    def invoice_reachable_states(self,status):
        self.allowed_targets(status);pending=[status];seen={status}
        while pending:
            for target in self.allowed_targets(pending.pop(0)):
                if target not in seen: seen.add(target);pending.append(target)
        return tuple(sorted(seen-{status}))

    def invoice_transition_path(self,status,target):
        self.allowed_targets(status);self.allowed_targets(target);pending=[(status,)];seen={status}
        while pending:
            path=pending.pop(0)
            if path[-1]==target: return path
            for node in self.allowed_targets(path[-1]):
                if node not in seen: seen.add(node);pending.append((*path,node))
        return None

    def invoice_transition_distance(self,status,target):
        path=self.invoice_transition_path(status,target)
        return len(path)-1 if path else None

    def invoice_validate_path(self,path):
        if not isinstance(path,(tuple,list)) or not 1<=len(path)<=100: raise ValueError('Invalid transition path')
        for status in path: self.allowed_targets(status)
        if any(not self.can_transition(a,b) for a,b in zip(path,path[1:])): raise ValueError('Forbidden transition')
        return tuple(path)

    def invoice_graph_report(self):
        return {'states':self.known_states(),'edges':self.invoice_transition_edges(),'terminal':self.invoice_terminal_states()}

    def invoice_validate_plan(self,plan):
        if not isinstance(plan,dict) or set(plan)!={'identity','expected','target','revision'}: raise ValueError('Invalid transition plan')
        _identity(plan['identity'])
        if not self.can_transition(plan['expected'],plan['target']) or type(plan['revision']) is not int or not 0<=plan['revision']<2**31-1: raise ValueError('Invalid transition plan')
        return dict(plan)

    def invoice_plan_preview(self,plan):
        plan=self.invoice_validate_plan(plan)
        return {'identity':plan['identity'],'status':plan['target'],'revision':plan['revision']+1,'terminal':self.is_terminal(plan['target'])}

    def invoice_batch_validate(self,plans):
        if not isinstance(plans,(list,tuple)) or not 1<=len(plans)<=100:raise ValueError('Invalid batch')
        rows=tuple(self.invoice_validate_plan(v) for v in plans)
        if len({v['identity'] for v in rows})!=len(rows):raise ValueError('Duplicate identity')
        return rows

    def invoice_batch_plan(self,targets):
        if not isinstance(targets,dict) or not 1<=len(targets)<=100:raise ValueError('Invalid targets')
        snapshot=self.state_inventory(tuple(targets))
        if any(v is None for v in snapshot.values()):raise LookupError("Invoice unavailable")
        return self.invoice_batch_validate([{"identity":k,"expected":snapshot[k][0],
            "revision":snapshot[k][1],"target":v} for k,v in targets.items()])

    def invoice_batch_preview(self,plans):
        return tuple(self.invoice_plan_preview(v) for v in self.invoice_batch_validate(plans))

    def invoice_batch_authorize(self,plans,*,actor,authorize):
        from .orm_tools import sync_call
        rows=self.invoice_batch_validate(plans)
        if actor is None or not callable(authorize) or any(sync_call(authorize,actor,dict(v)) is not True for v in rows):raise PermissionError('Invoice transition denied')
        return rows

    def invoice_batch_apply_authorized(self,plans,*,actor,authorize,confirmed=False):
        if confirmed is not True:raise PermissionError('Confirmation required')
        return self.apply_batch(self.invoice_batch_authorize(plans,actor=actor,authorize=authorize))

    def invoice_batch_stale(self,plans):
        rows=self.invoice_batch_validate(plans)
        snapshot=self.state_inventory(tuple(v["identity"] for v in rows))
        return tuple(v["identity"] for v in rows if snapshot[v["identity"]]!=(v["expected"],v["revision"]))

    def invoice_batch_require_current(self,plans):
        rows=self.invoice_batch_validate(plans)
        if self.invoice_batch_stale(rows):raise RuntimeError('Invoice revision conflict')
        return rows

    def invoice_batch_target_counts(self,plans):
        from collections import Counter
        return dict(Counter(v['target'] for v in self.invoice_batch_validate(plans)))

    def invoice_batch_terminal_targets(self,plans):
        return tuple(v['identity'] for v in self.invoice_batch_validate(plans) if self.is_terminal(v['target']))

    def invoice_batch_report(self,plans):
        rows=self.invoice_batch_validate(plans);stale=self.invoice_batch_stale(rows)
        return {'count':len(rows),'stale':stale,'ready':not stale,'targets':self.invoice_batch_target_counts(rows),'terminal':self.invoice_batch_terminal_targets(rows)}


    def state_inventory(self,identities):
        if not isinstance(identities,(list,tuple)) or not 1<=len(identities)<=100:
            raise ValueError("Invalid invoice inventory")
        keys=tuple(identities)
        for key in keys:_identity(key)
        if len(set(keys))!=len(keys):raise ValueError("Duplicate invoice")
        with self.db.transaction() as session:
            found={i:(status,revision) for i,status,revision in session.execute(
                select(InvoiceLifecycle.identity,InvoiceLifecycle.status,InvoiceLifecycle.revision)
                .where(InvoiceLifecycle.identity.in_(keys)))}
        for status,revision in found.values():
            if status not in _ALLOWED or type(revision) is not int or not 0<=revision<2**31:
                raise ValueError("Invalid stored invoice state")
        return {i:found.get(i) for i in keys}
