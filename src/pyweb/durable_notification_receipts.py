import time
from sqlalchemy import String,Integer,select,update
from sqlalchemy.orm import Mapped,mapped_column
from .database import Model

class DeliveryReceipt(Model):
    __tablename__="pyweb_delivery_receipts"
    id:Mapped[str]=mapped_column(String(64),primary_key=True)
    channel:Mapped[str]=mapped_column(String(80))
    status:Mapped[str]=mapped_column(String(20))
    updated:Mapped[int]=mapped_column(Integer)

class Receipts:
    def __init__(self,db):self.db=db
    def register(self,identity,channel):
        if not isinstance(identity,str) or not 1<=len(identity)<=64 or not isinstance(channel,str) or not 1<=len(channel)<=80:raise ValueError("Invalid receipt")
        with self.db.transaction() as s:s.add(DeliveryReceipt(id=identity,channel=channel,status="pending",updated=int(time.time())))
    def transition(self,identity,expected,target):
        if (expected,target) not in {("pending","accepted"),("pending","failed"),("accepted","delivered"),("accepted","failed"),("failed","pending")}:raise ValueError("Invalid transition")
        with self.db.transaction() as s:return s.execute(update(DeliveryReceipt).where(DeliveryReceipt.id==identity,DeliveryReceipt.status==expected).values(status=target,updated=int(time.time()))).rowcount==1
    def get(self,identity):
        with self.db.transaction() as s:
            row=s.get(DeliveryReceipt,identity)
            return None if row is None else {"channel":row.channel,"status":row.status,"updated":row.updated}
