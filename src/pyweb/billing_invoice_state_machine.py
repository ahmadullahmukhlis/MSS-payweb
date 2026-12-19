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
