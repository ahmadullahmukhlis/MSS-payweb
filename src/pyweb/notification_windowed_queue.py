"""Queue delivery with a fixed delivery window and current consent.

Suppressed and expired deliveries are terminal skips, not confirmed sends.
Transport failures propagate to normal queue retries. External delivery is
at-least-once; channel implementations should use the delivery identity.
"""
from datetime import datetime,timezone,timedelta
from .notification_queue_adapter import NotificationJobs,validate_entry
from .notification_expiration_policy import NotificationExpiry
from .orm_tools import sync_call
import re


class DeliveryTooEarly(RuntimeError):
    pass


def _now(clock):
    value=sync_call(clock)
    if not isinstance(value,datetime) or value.utcoffset() is None:
        raise ValueError("Expected aware delivery clock")
    return value.astimezone(timezone.utc)


class WindowedNotifications:
    def __init__(self,jobs,*,consent,clock=None,name="notification.windowed"):
        if not isinstance(jobs,NotificationJobs) or not callable(consent):
            raise TypeError("Expected notification jobs and current consent policy")
        if not isinstance(name,str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,160}",name):
            raise ValueError("Invalid windowed job name")
        self.jobs,self.consent,self.name=jobs,consent,name
        self.clock=(lambda:datetime.now(timezone.utc)) if clock is None else clock
        if not callable(self.clock):raise TypeError("Expected clock")
        self.handler=self.deliver
        if not jobs.queue.register_if_missing(name,self.handler):
            raise ValueError("Windowed handler already registered")

    def _expiry(self,expiry):
        if not isinstance(expiry,NotificationExpiry) or expiry.ttl>timedelta(days=365):
            raise ValueError("Invalid delivery window")
        return NotificationExpiry.from_dict(expiry.as_dict())

    def dispatch(self,entry,expiry,*,actor,authorize,session=None):
        delivery=validate_entry(self.jobs,entry)
        expiry=self._expiry(expiry)
        now=_now(self.clock)
        if expiry.expired(now):raise ValueError("Delivery window expired")
        if expiry.created_at-now>timedelta(days=365):raise ValueError("Delivery scheduled too far ahead")
        if actor is None or not callable(authorize) or sync_call(
                authorize,actor,delivery["channel"],delivery["recipient"]) is not True:
            raise PermissionError("Delivery denied")
        if self.jobs.queue.handlers.get(self.name) is not self.handler:
            raise RuntimeError("Windowed handler unavailable")
        return self.jobs.queue.dispatch_at(self.name,max(now,expiry.created_at),
            {"delivery":delivery,"expiry":expiry.as_dict()},session=session)

    def deliver(self,payload):
        if not isinstance(payload,dict) or set(payload)!={"delivery","expiry"}:
            raise ValueError("Invalid windowed envelope")
        delivery=validate_entry(self.jobs,payload["delivery"])
        expiry=self._expiry(NotificationExpiry.from_dict(payload["expiry"]))
        now=_now(self.clock)
        if expiry.expired(now):return {"state":"expired"}
        if not expiry.active(now):raise DeliveryTooEarly("Delivery window not open")
        if sync_call(self.consent,delivery["recipient"],delivery["channel"]) is not True:
            return {"state":"suppressed"}
        # A slow consent check must not admit an already expired message.
        now=_now(self.clock)
        if expiry.expired(now):return {"state":"expired"}
        if not expiry.active(now):raise DeliveryTooEarly("Delivery window not open")
        self.jobs.deliver(delivery)
        return {"state":"submitted"}
