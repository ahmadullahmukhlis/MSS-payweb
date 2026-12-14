"""Durable transition-only Horizon alert notifications."""
import time,re
from sqlalchemy import String,Boolean,BigInteger,select
from sqlalchemy.orm import Mapped,mapped_column
from sqlalchemy.exc import IntegrityError
from .database import Model
from .horizon_alerts import inspect_queue,AlertPolicy
class AlertState(Model):
    __tablename__="pyweb_horizon_alert_state"
    namespace:Mapped[str]=mapped_column(String(80),primary_key=True)
    code:Mapped[str]=mapped_column(String(40),primary_key=True)
    active:Mapped[bool]=mapped_column(Boolean)
    observed_at:Mapped[int]=mapped_column(BigInteger)
CODES=("failure-rate","retry-rate","average-runtime")
def publish(queue,job,*,namespace="default",minutes=60,policy=AlertPolicy()):
    if not isinstance(namespace,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,80}",namespace) or job not in queue.handlers:raise ValueError("Configured queue and namespace required")
    if not queue.history_enabled:raise ValueError("Queue history required")
    # Capture the observation before querying history; reject stale concurrent observations.
    stamp=time.time_ns()//1000
    report=inspect_queue(queue.db,minutes=minutes,policy=policy)
    if not report["sufficient_samples"]:return []
    alerts=set(report["alerts"])
    for attempt in range(2):
        try:
            with queue.db.transaction() as s:
                result=[]
                for code in CODES:
                    row=s.get(AlertState,(namespace,code),with_for_update=True);active=code in alerts
                    if row is not None and row.observed_at>=stamp:continue
                    previous=row.active if row else False
                    if row is None:s.add(AlertState(namespace=namespace,code=code,active=active,observed_at=stamp));s.flush()
                    else:row.active=active;row.observed_at=stamp
                    if active!=previous:
                        payload={"namespace":namespace,"code":code,"active":active,"observed_at":stamp}
                        queue.dispatch(job,payload,session=s);result.append(payload)
                return result
        except IntegrityError:
            if attempt:raise
