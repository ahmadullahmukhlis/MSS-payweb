"""Bounded maintenance of old read notifications; never removes unread rows."""
from hashlib import sha256
import hmac,json
from sqlalchemy import select,delete,and_,or_,exists
from .notification_read_state import InboxReadRow,InboxReadStore
from .database_notifications import NotificationContent
from .orm_tools import sync_call

def _scope(store,recipient,cutoff,limit,actor,authorize,action):
    if not isinstance(store,InboxReadStore):raise TypeError("Expected inbox store")
    store.identity(recipient,"validation")
    stamp=store.timestamp(cutoff)
    if type(limit) is not int or not 1<=limit<=100:raise ValueError("Invalid retention batch")
    if actor is None or not callable(authorize) or sync_call(authorize,actor,recipient,action) is not True:raise PermissionError("Notification retention denied")
    return stamp

def _rows(session,recipient,stamp,limit):
    return session.execute(select(InboxReadRow.notification_id,InboxReadRow.created,InboxReadRow.read_at,
        NotificationContent.topic,NotificationContent.payload).join(NotificationContent,and_(
            NotificationContent.recipient==InboxReadRow.recipient,NotificationContent.notification_id==InboxReadRow.notification_id))
        .where(InboxReadRow.recipient==recipient,InboxReadRow.read_at.is_not(None),InboxReadRow.read_at<=stamp)
        .order_by(InboxReadRow.read_at,InboxReadRow.notification_id).limit(limit+1)).all()

def _report(rows,recipient,stamp,limit):
    selected=rows[:limit]
    summary=[(row[0],row[1],row[2],row[3],sha256(row[4].encode()).hexdigest()) for row in selected]
    version=sha256(json.dumps([recipient,stamp,limit,summary],ensure_ascii=False,separators=(",",":")).encode()).hexdigest()
    return {"selected":len(selected),"more":len(rows)>limit,"cutoff":stamp,"version":version,
        "oldest_read_at":selected[0][2] if selected else None,"newest_read_at":selected[-1][2] if selected else None}

def preview_read_retention(store,recipient,cutoff,*,actor,authorize,limit=100):
    stamp=_scope(store,recipient,cutoff,limit,actor,authorize,"preview")
    with store.db.transaction() as session:return _report(_rows(session,recipient,stamp,limit),recipient,stamp,limit)

def prune_read_retention(store,recipient,cutoff,*,actor,authorize,expected,confirmed=False,limit=100):
    stamp=_scope(store,recipient,cutoff,limit,actor,authorize,"prune")
    if confirmed is not True:raise PermissionError("Confirmation required")
    if not isinstance(expected,str) or len(expected)!=64 or any(c not in "0123456789abcdef" for c in expected):raise ValueError("Invalid retention version")
    with store.db.transaction() as session:
        rows=_rows(session,recipient,stamp,limit);report=_report(rows,recipient,stamp,limit)
        if not hmac.compare_digest(report["version"],expected):raise LookupError("Retention selection changed")
        if not report["selected"]:return {**report,"removed":0}
        conditions=[]
        for key,created,read_at,topic,payload in rows[:limit]:
            conditions.append(and_(InboxReadRow.notification_id==key,InboxReadRow.created==created,InboxReadRow.read_at==read_at,
                exists(select(NotificationContent.notification_id).where(NotificationContent.recipient==recipient,
                    NotificationContent.notification_id==key,NotificationContent.topic==topic,NotificationContent.payload==payload))))
        count=session.execute(delete(InboxReadRow).where(InboxReadRow.recipient==recipient,or_(*conditions)).execution_options(synchronize_session=False)).rowcount
        if count!=report["selected"]:raise LookupError("Retention selection changed")
        return {**report,"removed":count}
