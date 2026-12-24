"""Replay-safe digest enqueue using the transactional webhook inbox.

Install the existing InboxEvent and Job tables. Deduplication applies to
each prepared digest delivery, not an entire window or external delivery.
Keep inbox receipts for the full replay horizon; deleting receipts allows
new jobs. Delivery workers still require idempotent transport behavior.
"""
from dataclasses import dataclass
import re
from .notification_digest_queue import DigestQueue
from .persistent_webhook_inbox import inbox_consume_batch
from .cache_json_codec import canonical_cache_bytes,JsonCacheCodec


@dataclass(frozen=True)
class DigestEnqueueReceipt:
    delivery_id:str
    created:bool
    job_id:int|None


class DurableDigestQueue:
    def __init__(self,digests,*,namespace):
        if not isinstance(digests,DigestQueue):
            raise TypeError("Expected digest queue")
        if not isinstance(namespace,str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,64}",namespace):
            raise ValueError("Invalid digest namespace")
        self.digests=digests
        self.source="notification-digest:"+namespace

    def dispatch(self,digest_id,events,*,actor,authorize,consent,render):
        prepared=self.digests.prepare(digest_id,events,actor=actor,authorize=authorize,
                                      consent=consent,render=render)
        if not prepared:return ()
        jobs=self.digests.jobs
        queue=jobs.queue
        if not queue.registered(jobs.name):
            raise RuntimeError("Digest handler unavailable")
        entries=[]
        for payload in prepared:
            envelope={"job":jobs.name,"delivery":payload}
            raw=canonical_cache_bytes(envelope,maximum=1048576)
            snapshot=JsonCacheCodec(1048576).decode(raw)
            entries.append((self.source,payload["delivery_id"],snapshot))
        created={}
        def enqueue(session,envelope):
            payload=envelope["delivery"]
            created[payload["delivery_id"]]=queue.dispatch(envelope["job"],payload,session=session)
        with queue.db.transaction() as session:
            outcomes=inbox_consume_batch(session,entries,enqueue,maximum=100)
            return tuple(DigestEnqueueReceipt(identity,accepted,created.get(identity))
                         for (_,identity,_),accepted in zip(entries,outcomes))
