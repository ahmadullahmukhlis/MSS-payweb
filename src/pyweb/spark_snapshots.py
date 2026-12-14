"""Fail-closed cached entitlement decisions scoped to a verified billing identity."""
import json,time
from sqlalchemy import String,Text,BigInteger,select
from sqlalchemy.orm import Mapped,mapped_column
from sqlalchemy.exc import IntegrityError
from .database import Model
from .spark_entitlements import SaaSPlans
from .billing_advanced import identifier
class Snapshot(Model):
    __tablename__="pyweb_spark_snapshots"
    customer:Mapped[str]=mapped_column(String(244),primary_key=True)
    subscription:Mapped[str]=mapped_column(String(244),primary_key=True)
    capabilities:Mapped[str]=mapped_column(Text)
    observed:Mapped[int]=mapped_column(BigInteger)
    expires:Mapped[int]=mapped_column(BigInteger)
class CachedPlans:
    def __init__(self,db,plans,*,ttl=60,clock=time.time):
        if not isinstance(plans,SaaSPlans) or type(ttl) is not int or not 1<=ttl<=300:raise ValueError("Invalid cache configuration")
        self.db,self.plans,self.ttl,self.clock=db,plans,ttl,clock
    def refresh(self,principal,customer,subscription):
        identifier(customer,"cus");identifier(subscription,"sub")
        stamp=int(self.clock()*1000000)
        # Provider result is not trusted until SaaSPlans verifies customer and policy.
        granted=self.plans.capabilities(principal,customer,subscription)
        raw=json.dumps(sorted(granted))
        for attempt in range(2):
            try:
                with self.db.transaction() as s:
                    row=s.get(Snapshot,(customer,subscription),with_for_update=True)
                    if row is None:s.add(Snapshot(customer=customer,subscription=subscription,capabilities=raw,observed=stamp,expires=stamp+self.ttl*1000000));s.flush()
                    elif stamp>row.observed:row.capabilities=raw;row.observed=stamp;row.expires=stamp+self.ttl*1000000
                return self.capabilities(principal,customer,subscription)
            except IntegrityError:
                if attempt:raise
    def capabilities(self,principal,customer,subscription):
        self.plans.billing._permit(principal,customer,"subscription_entitlements")
        identifier(subscription,"sub")
        with self.db.transaction() as s:
            row=s.get(Snapshot,(customer,subscription))
            if row is None or row.expires<=int(self.clock()*1000000):return frozenset()
            current=frozenset().union(*self.plans.plans.values())
            try:
                values=json.loads(row.capabilities)
            except (TypeError,ValueError,RecursionError):
                return frozenset()
            if not isinstance(values,list) or len(values)>10000 or any(not isinstance(v,str) for v in values):
                return frozenset()
            return frozenset(values)&current
    def invalidate(self,principal,customer,subscription):
        self.plans.billing._permit(principal,customer,"subscription_entitlements:invalidate")
        identifier(subscription,"sub")
        stamp=int(self.clock()*1000000)
        for attempt in range(2):
            try:
                with self.db.transaction() as s:
                    row=s.get(Snapshot,(customer,subscription),with_for_update=True)
                    if row is None:
                        s.add(Snapshot(customer=customer,subscription=subscription,capabilities="[]",observed=stamp,expires=0))
                        s.flush()
                    elif row.observed<=stamp:
                        row.capabilities="[]";row.observed=stamp;row.expires=0
                return
            except IntegrityError:
                if attempt:raise
