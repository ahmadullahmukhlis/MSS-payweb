"""Aggregate explicitly authorized notifications into digest queue jobs.

A digest ID identifies a caller-owned delivery window. The queue does not
deduplicate delivery IDs: callers must use an idempotent delivery channel.
"""
from dataclasses import dataclass,replace
from datetime import datetime, timezone
from hashlib import sha256
from itertools import islice
import json
import re

from .notification_queue_adapter import NotificationJobs
from .notification_payload_budget import encode_notification, decode_notification
from .orm_tools import sync_call

_ID = re.compile(r"[A-Za-z0-9_.:-]{1,160}")


@dataclass(frozen=True)
class DigestEvent:
    event_id: str
    recipient: str
    channel: str
    topic: str
    occurred_at: datetime
    payload: dict


def _text(value, maximum):
    if (not isinstance(value,str) or not 1 <= len(value) <= maximum
            or any(ord(c)<32 or ord(c)==127 for c in value)):
        raise ValueError("Invalid digest identity")
    return value


class DigestQueue:
    def __init__(self, jobs, *, max_events=1000, max_event_bytes=8192,
                 max_total_bytes=1048576, max_groups=100):
        if not isinstance(jobs,NotificationJobs):
            raise TypeError("Expected notification queue adapter")
        for value,upper in ((max_events,10000),(max_event_bytes,32768),
                            (max_total_bytes,16777216),(max_groups,100)):
            if type(value) is not int or not 1<=value<=upper:
                raise ValueError("Invalid digest budget")
        self.jobs=jobs
        self.max_events=max_events
        self.max_event_bytes=max_event_bytes
        self.max_total_bytes=max_total_bytes
        self.max_groups=max_groups

    def prepare(self, digest_id, events, *, actor, authorize, consent, render, window=None):
        if not isinstance(digest_id,str) or not _ID.fullmatch(digest_id):
            raise ValueError("Invalid digest ID")
        if actor is None or not all(callable(v) for v in (authorize,consent,render)):
            raise PermissionError("Digest policy required")
        if window is not None:
            if (not isinstance(window,(tuple,list)) or len(window)!=2 or any(
                not isinstance(v,datetime) or v.utcoffset() is None for v in window)):
                raise ValueError("Expected aware digest window")
            window=tuple(v.astimezone(timezone.utc) for v in window)
            if window[0]>=window[1]:raise ValueError("Invalid digest window")
        groups={}
        admitted=[]
        seen=set()
        total=0
        for index,event in enumerate(islice(events,self.max_events+1)):
            if index>=self.max_events or not isinstance(event,DigestEvent):
                raise ValueError("Invalid or excessive digest events")
            if (not isinstance(event.event_id,str) or not _ID.fullmatch(event.event_id)
                    or not isinstance(event.occurred_at,datetime) or event.occurred_at.utcoffset() is None):
                raise ValueError("Invalid event identity or timestamp")
            stamp=event.occurred_at.astimezone(timezone.utc)
            if window is not None and not window[0]<=stamp<window[1]:
                raise ValueError("Event outside digest window")
            key=(_text(event.recipient,512),_text(event.channel,160),_text(event.topic,160))
            if not self.jobs.has_channel(event.channel):
                raise ValueError("Unknown digest channel")
            identity=(key,event.event_id)
            if identity in seen:
                raise ValueError("Duplicate digest event")
            seen.add(identity)
            raw=encode_notification(event.payload,maximum=self.max_event_bytes)
            snapshot=replace(event,occurred_at=event.occurred_at.astimezone(timezone.utc),
                             payload=decode_notification(raw,maximum=self.max_event_bytes))
            admitted.append(snapshot)
            total+=len(raw)
            if total>self.max_total_bytes:
                raise ValueError("Digest payload budget exceeded")
            groups.setdefault(key,[]).append((event.occurred_at.astimezone(timezone.utc),
                                              event.event_id,raw))
            if len(groups)>self.max_groups:
                raise ValueError("Digest group budget exceeded")
        for snapshot in admitted:
            if sync_call(authorize,actor,snapshot) is not True:
                raise PermissionError("Digest event denied")
        entries=[]
        for (recipient,channel,topic),rows in sorted(groups.items()):
            if sync_call(consent,recipient,channel,topic) is not True:
                continue
            rows.sort(key=lambda row:(row[0],row[1]))
            records=tuple({"event_id":event_id,"occurred_at":stamp.isoformat(),
                           "payload":decode_notification(raw,maximum=self.max_event_bytes)}
                          for stamp,event_id,raw in rows)
            message=sync_call(render,recipient,channel,topic,records)
            material=json.dumps([digest_id,recipient,channel,topic],ensure_ascii=True,
                                separators=(",",":")).encode("ascii")
            entries.append({"channel":channel,"recipient":recipient,
                            "delivery_id":"digest:"+sha256(material).hexdigest(),
                            "message":message})
        return self.jobs.prepare_batch(entries,max_total=self.max_total_bytes) if entries else ()

    def dispatch(self, digest_id, events, *, actor, authorize, consent, render, window=None):
        prepared=self.prepare(digest_id,events,actor=actor,authorize=authorize,consent=consent,render=render,window=window)
        if not prepared:
            return ()
        # Consent was evaluated during preparation; delivery handlers must
        # independently enforce send-time policy.
        with self.jobs.queue.db.transaction() as session:
            return tuple(self.jobs.queue.dispatch(self.jobs.name,p,session=session) for p in prepared)
