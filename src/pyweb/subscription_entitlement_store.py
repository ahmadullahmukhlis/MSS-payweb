import time
from sqlalchemy import String,Integer,delete
from sqlalchemy.orm import Mapped,mapped_column
from .database import Model

class Entitlement(Model):
    __tablename__="pyweb_entitlements"
    subject:Mapped[str]=mapped_column(String(160),primary_key=True)
    capability:Mapped[str]=mapped_column(String(100),primary_key=True)
    source:Mapped[str]=mapped_column(String(160),primary_key=True)
    expires_at:Mapped[int|None]=mapped_column(Integer,nullable=True)

class Entitlements:
    def __init__(self,db,*,clock=time.time):self.db,self.clock=db,clock
    @staticmethod
    def validate(subject,capability,source):
        if any(not isinstance(x,str) or not 1<=len(x)<=limit for x,limit in ((subject,160),(capability,100),(source,160))):raise ValueError("Invalid entitlement")
    def grant(self,subject,capability,source,*,expires_at=None):
        self.validate(subject,capability,source)
        if expires_at is not None and (type(expires_at) is not int or expires_at<0):raise ValueError("Invalid expiration")
        with self.db.transaction() as s:s.merge(Entitlement(subject=subject,capability=capability,source=source,expires_at=expires_at))
    def allows(self,subject,capability):
        from sqlalchemy import select,or_
        now=int(self.clock())
        with self.db.transaction() as s:
            return s.scalars(select(Entitlement.subject).where(Entitlement.subject==subject,Entitlement.capability==capability,or_(Entitlement.expires_at.is_(None),Entitlement.expires_at>now)).limit(1)).first() is not None
    def revoke(self,subject,capability,source):
        self.validate(subject,capability,source)
        with self.db.transaction() as s:return bool(s.execute(delete(Entitlement).where(Entitlement.subject==subject,Entitlement.capability==capability,Entitlement.source==source)).rowcount)
