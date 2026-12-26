"""Private SQL outbox inventory and reviewed delivered-entry cleanup.

Cleanup never deletes a Redis job or pending SQL submission. UUID ordering
is lexical, not chronological; select explicit entries for retention.
"""
from dataclasses import dataclass
from hashlib import sha256
import hmac,json
from sqlalchemy import select,delete,func
from .redis_queue_outbox import RedisOutbox,RedisOutboxEntry as Entry
from .redis_job_queue import _identity,_integer
from .orm_tools import sync_call


def _permit(outbox,actor,authorize,action,identity=None):
    if not isinstance(outbox,RedisOutbox):raise TypeError("Expected RedisOutbox")
    if actor is None or not callable(authorize) or sync_call(authorize,actor,action,identity) is not True:
        raise PermissionError("Outbox operation denied")


def outbox_inventory(outbox,actor,authorize,*,delivered=False,after="",limit=50):
    if type(delivered) is not bool:raise ValueError("Invalid delivery state")
    _integer(limit,1,100)
    if after!="":_identity(after)
    _permit(outbox,actor,authorize,"inventory-delivered" if delivered else "inventory-pending")
    with outbox.db.transaction() as s:
        rows=s.execute(select(Entry.id,Entry.name,Entry.delivered,Entry.job_id).where(
            Entry.queue_key==outbox.key,Entry.delivered.is_(delivered),Entry.id>after)
            .order_by(Entry.id).limit(limit+1)).all()
    items=[dict(zip(("id","name","delivered","job_id"),row)) for row in rows[:limit]]
    return {"items":items,"next_after":items[-1]["id"] if len(rows)>limit else None}


def outbox_counts(outbox,actor,authorize):
    _permit(outbox,actor,authorize,"counts")
    with outbox.db.transaction() as s:
        rows=dict(s.execute(select(Entry.delivered,func.count()).where(Entry.queue_key==outbox.key)
                            .group_by(Entry.delivered)).all())
    pending,delivered=rows.get(False,0),rows.get(True,0)
    return {"pending":pending,"delivered":delivered,"total":pending+delivered}


@dataclass(frozen=True)
class CleanupEntry:
    id:str
    job_id:str


def _plan(outbox,actor,authorize,entries,action):
    if not isinstance(entries,(tuple,list)) or not 1<=len(entries)<=100:
        raise ValueError("Invalid cleanup selection")
    rows=[]
    for item in entries:
        if not isinstance(item,CleanupEntry):raise ValueError("Invalid cleanup entry")
        rows.append((_identity(item.id),_identity(item.job_id)))
    if len({r[0] for r in rows})!=len(rows):raise ValueError("Duplicate cleanup entry")
    rows=tuple(sorted(rows))
    for identity,_ in rows:_permit(outbox,actor,authorize,action,identity)
    return rows


def _digest(outbox,rows):
    return sha256(json.dumps([outbox.key,rows],separators=(",",":")).encode()).hexdigest()


def review_cleanup(outbox,actor,authorize,entries):
    rows=_plan(outbox,actor,authorize,entries,"review-cleanup")
    ids=[i for i,_ in rows]
    with outbox.db.transaction() as s:
        found=set(s.execute(select(Entry.id,Entry.job_id).where(Entry.queue_key==outbox.key,
                            Entry.delivered.is_(True),Entry.id.in_(ids))).all())
    return {"ready":found==set(rows),"count":len(rows),"digest":_digest(outbox,rows)}


def apply_cleanup(outbox,actor,authorize,entries,*,digest,confirmed=False):
    if confirmed is not True:raise PermissionError("Cleanup confirmation required")
    rows=_plan(outbox,actor,authorize,entries,"cleanup")
    if not isinstance(digest,str) or not digest.isascii() or not hmac.compare_digest(digest,_digest(outbox,rows)):
        raise ValueError("Cleanup review mismatch")
    class Conflict(Exception):pass
    try:
        with outbox.db.transaction() as s:
            for identity,job in rows:
                changed=s.execute(delete(Entry).where(Entry.queue_key==outbox.key,Entry.id==identity,
                    Entry.job_id==job,Entry.delivered.is_(True))).rowcount
                if changed!=1:raise Conflict()
        return {"deleted":len(rows),"conflict":False}
    except Conflict:return {"deleted":0,"conflict":True}
