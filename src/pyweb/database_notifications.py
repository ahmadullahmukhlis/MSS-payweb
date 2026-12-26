"""Database notification content with atomic creation of the associated read state."""
from datetime import datetime,timezone
import re
from sqlalchemy import ForeignKeyConstraint,String,Text,select,func
from sqlalchemy.orm import Mapped,mapped_column
from .database import Model
from .notification_read_state import InboxReadRow,InboxReadStore
from .notification_payload_budget import encode_notification
from .http_json_body_strict import decode_strict_json

class NotificationContent(Model):
    __tablename__="pyweb_notification_content"
    __hidden__=("payload",)
    __table_args__=(ForeignKeyConstraint(["recipient","notification_id"],
        ["pyweb_notification_read_states.recipient","pyweb_notification_read_states.notification_id"],ondelete="CASCADE"),)
    recipient:Mapped[str]=mapped_column(String(128),primary_key=True)
    notification_id:Mapped[str]=mapped_column(String(128),primary_key=True)
    topic:Mapped[str]=mapped_column(String(80))
    payload:Mapped[str]=mapped_column(Text)

class DatabaseNotifications:
    def __init__(self,db):
        self.db=db;self.read_state=InboxReadStore(db)

    def _prepare(self,recipient,notification_id,topic,payload,created):
        self.read_state.identity(recipient,notification_id)
        if not isinstance(topic,str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,80}",topic):
            raise ValueError("Invalid notification topic")
        raw=encode_notification(payload,maximum=16384)
        decode_strict_json(raw,max_bytes=16384,max_depth=16,max_nodes=4096)
        return recipient,notification_id,topic,raw.decode(),self.read_state.timestamp(created)

    def send(self,recipient,notification_id,topic,payload,*,created=None):
        self.send_many([(recipient,notification_id,topic,payload)],created=created)
        return notification_id

    def send_many(self,entries,*,created=None):
        if not isinstance(entries,(list,tuple)) or not 1<=len(entries)<=100:
            raise ValueError("Invalid notification batch")
        now=datetime.now(timezone.utc) if created is None else created
        rows=[];seen=set();size=0
        for entry in entries:
            if not isinstance(entry,(tuple,list)) or len(entry)!=4:raise ValueError("Invalid notification entry")
            row=self._prepare(*entry,now)
            key=row[:2]
            if key in seen:raise ValueError("Duplicate notification")
            seen.add(key);size+=len(row[3].encode())
            if size>262144:raise ValueError("Notification batch exceeds budget")
            rows.append(row)
        with self.db.transaction() as session:
            session.add_all([InboxReadRow(recipient=r,notification_id=i,created=stamp,read_at=None)
                for r,i,topic,payload,stamp in rows])
            session.flush()
            session.add_all([NotificationContent(recipient=r,notification_id=i,topic=topic,payload=payload)
                for r,i,topic,payload,stamp in rows])
            session.flush()
        return tuple((row[0],row[1]) for row in rows)

    def get(self,recipient,notification_id):
        self.read_state.identity(recipient,notification_id)
        with self.db.transaction() as s:
            row=s.execute(select(NotificationContent.topic,NotificationContent.payload,InboxReadRow.created,InboxReadRow.read_at)
                .join(InboxReadRow,(InboxReadRow.recipient==NotificationContent.recipient)&(InboxReadRow.notification_id==NotificationContent.notification_id))
                .where(NotificationContent.recipient==recipient,NotificationContent.notification_id==notification_id)).one_or_none()
        if row is None:return None
        return {"notification_id":notification_id,"topic":row.topic,"payload":decode_strict_json(row.payload.encode(),max_bytes=16384,max_depth=16,max_nodes=4096),"created":row.created,"read_at":row.read_at}

    @staticmethod
    def _topic(topic):
        if topic is not None and (not isinstance(topic,str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,80}",topic)):
            raise ValueError("Invalid notification topic")
        return topic

    def counts(self,recipient,*,topic=None):
        self.read_state.identity(recipient,"validation");self._topic(topic)
        stmt=select(InboxReadRow.read_at.is_(None),func.count()).join_from(NotificationContent,InboxReadRow,
            (InboxReadRow.recipient==NotificationContent.recipient)&(InboxReadRow.notification_id==NotificationContent.notification_id)).where(NotificationContent.recipient==recipient)
        if topic is not None:stmt=stmt.where(NotificationContent.topic==topic)
        with self.db.transaction() as s:counts=dict(s.execute(stmt.group_by(InboxReadRow.read_at.is_(None))).all())
        return {"read":counts.get(False,0),"unread":counts.get(True,0),"total":sum(counts.values())}

    def get_many(self,recipient,ids,*,max_total=262144):
        if type(max_total) is not int or not 1<=max_total<=262144:raise ValueError("Invalid batch budget")
        if not isinstance(ids,(tuple,list)) or not 1<=len(ids)<=16:raise ValueError("Invalid detail selection")
        ids=self.read_state.validate_selection(recipient,ids)
        stmt=select(NotificationContent.notification_id,NotificationContent.topic,NotificationContent.payload,InboxReadRow.created,InboxReadRow.read_at).join(
            InboxReadRow,(InboxReadRow.recipient==NotificationContent.recipient)&(InboxReadRow.notification_id==NotificationContent.notification_id)).where(
            NotificationContent.recipient==recipient,NotificationContent.notification_id.in_(ids))
        with self.db.transaction() as s:rows={row.notification_id:row for row in s.execute(stmt)}
        if set(rows)!=set(ids):raise LookupError("Notification not found")
        total=0;result=[]
        for key in ids:
            row=rows[key];raw=row.payload.encode("utf-8");total+=len(raw)
            if total>max_total:raise ValueError("Notification detail budget exceeded")
            payload=decode_strict_json(raw,max_bytes=16384,max_depth=16,max_nodes=4096)
            if not isinstance(payload,dict):raise ValueError("Invalid notification content")
            result.append({"notification_id":key,"topic":row.topic,"payload":payload,"created":row.created,"read_at":row.read_at})
        return result

    def page(self,recipient,*,after="",limit=20,state="all",topic=None):
        self.read_state.identity(recipient,"validation");self._topic(topic)
        if not isinstance(after,str) or len(after)>128 or any(ord(c)<32 for c in after) or type(limit) is not int or not 1<=limit<=50 or state not in ("all","read","unread"):
            raise ValueError("Invalid notification page")
        stmt=select(NotificationContent.notification_id,NotificationContent.topic,InboxReadRow.created,InboxReadRow.read_at).join(
            InboxReadRow,(InboxReadRow.recipient==NotificationContent.recipient)&(InboxReadRow.notification_id==NotificationContent.notification_id)).where(
            NotificationContent.recipient==recipient,NotificationContent.notification_id>after)
        if topic is not None:stmt=stmt.where(NotificationContent.topic==topic)
        if state!="all":stmt=stmt.where(InboxReadRow.read_at.is_(None) if state=="unread" else InboxReadRow.read_at.is_not(None))
        with self.db.transaction() as s:
            rows=[dict(row) for row in s.execute(stmt.order_by(NotificationContent.notification_id).limit(limit+1)).mappings()]
        return {"data":rows[:limit],"next":rows[limit-1]["notification_id"] if len(rows)>limit else None}
