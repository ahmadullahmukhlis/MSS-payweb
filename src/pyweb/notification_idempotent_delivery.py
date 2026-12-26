"""Idempotent database notification delivery while the original row is retained."""
from datetime import datetime,timezone
from sqlalchemy.exc import IntegrityError
from .database_notifications import DatabaseNotifications,NotificationContent
from .notification_read_state import InboxReadRow
from .http_json_body_strict import decode_strict_json
from .json_serialization import json_equal

class NotificationIdentityConflict(ValueError):
    """A retained notification identity belongs to different content."""

class IdempotentDatabaseNotifications(DatabaseNotifications):
    def send_once(self,recipient,notification_id,topic,payload,*,created=None):
        return self.send_many_once([(recipient,notification_id,topic,payload)],created=created)[0]

    def send_many_once(self,entries,*,created=None):
        if not isinstance(entries,(list,tuple)) or not 1<=len(entries)<=100:
            raise ValueError("Invalid notification batch")
        now=datetime.now(timezone.utc) if created is None else created
        plan=[];seen=set();total=0
        for entry in entries:
            if not isinstance(entry,(tuple,list)) or len(entry)!=4:raise ValueError("Invalid notification entry")
            row=self._prepare(*entry,now);key=row[:2]
            if key in seen:raise ValueError("Duplicate notification identity")
            seen.add(key);total+=len(row[3].encode())
            if total>262144:raise ValueError("Notification batch exceeds budget")
            plan.append(row)
        # Retry a concurrent unique-key insertion once using a new transaction.
        # This cannot promise deduplication after intentional retention deletion.
        for attempt in range(2):
            try:
                return self._persist_once(plan)
            except IntegrityError:
                if attempt:raise

    def _persist_once(self,plan):
        report={}
        with self.db.transaction() as session:
            # Stable key order reduces lock ordering conflicts between batches.
            for recipient,identity,topic,payload,stamp in sorted(plan,key=lambda row:row[:2]):
                key=(recipient,identity)
                read=session.get(InboxReadRow,key,with_for_update=True)
                content=session.get(NotificationContent,key,with_for_update=True)
                if read is not None or content is not None:
                    if read is None or content is None or content.topic!=topic:
                        raise NotificationIdentityConflict("Notification identity conflict")
                    old=decode_strict_json(content.payload.encode(),max_bytes=16384,max_depth=16,max_nodes=4096)
                    new=decode_strict_json(payload.encode(),max_bytes=16384,max_depth=16,max_nodes=4096)
                    if not json_equal(old,new):raise NotificationIdentityConflict("Notification identity conflict")
                    report[key]="existing"
                    continue
                session.add(InboxReadRow(recipient=recipient,notification_id=identity,created=stamp,read_at=None))
                session.flush()
                session.add(NotificationContent(recipient=recipient,notification_id=identity,topic=topic,payload=payload))
                session.flush()
                report[key]="created"
        return tuple({"recipient":r,"notification_id":i,"status":report[(r,i)]} for r,i,*_ in plan)
