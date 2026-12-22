from dataclasses import dataclass, replace
from datetime import datetime, timezone, timedelta

@dataclass(frozen=True)
class ReadState:
    created_at: datetime
    read_at: datetime | None = None
    def __post_init__(self):
        if self.created_at.utcoffset() is None or (self.read_at is not None and (self.read_at.utcoffset() is None or self.read_at.astimezone(timezone.utc)<self.created_at.astimezone(timezone.utc))):
            raise ValueError("Invalid notification timestamps")
    @property
    def unread(self):
        return self.read_at is None
    def mark_read(self, now):
        if now.utcoffset() is None or now.astimezone(timezone.utc)<self.created_at.astimezone(timezone.utc):
            raise ValueError("Invalid read timestamp")
        return self if not self.unread else replace(self,read_at=now.astimezone(timezone.utc))
    def mark_unread(self):
        return replace(self,read_at=None)

    @property
    def read_latency_seconds(self):
        """Elapsed absolute seconds, independent of local time-zone transitions."""
        if self.unread:
            return None
        return (self.read_at.astimezone(timezone.utc) - self.created_at.astimezone(timezone.utc)).total_seconds()

    def is_read(self):
        return not self.unread

    def age_seconds(self,now):
        if now.utcoffset() is None: raise ValueError('Timezone required')
        return max(0,(now.astimezone(timezone.utc)-self.created_at.astimezone(timezone.utc)).total_seconds())

    def unread_seconds(self,now):
        return self.age_seconds(now) if self.unread else self.read_latency_seconds

    def read_before(self,deadline):
        if deadline.utcoffset() is None: raise ValueError('Timezone required')
        return not self.unread and self.read_at.astimezone(timezone.utc)<=deadline.astimezone(timezone.utc)

    def overdue(self,now,maximum):
        if not isinstance(maximum,timedelta) or maximum<timedelta(0): raise ValueError('Invalid unread threshold')
        return self.unread and self.age_seconds(now)>=maximum.total_seconds()

    def as_dict(self):
        return {'created_at':self.created_at.astimezone(timezone.utc).isoformat(),'read_at':None if self.unread else self.read_at.astimezone(timezone.utc).isoformat()}

    @classmethod
    def from_dict(cls,value):
        if not isinstance(value,dict) or set(value)!={'created_at','read_at'} or not isinstance(value['created_at'],str) or len(value['created_at'])>64 or (value['read_at'] is not None and (not isinstance(value['read_at'],str) or len(value['read_at'])>64)): raise ValueError('Invalid read state')
        return cls(datetime.fromisoformat(value['created_at']),None if value['read_at'] is None else datetime.fromisoformat(value['read_at']))

    def merge(self,other):
        if not isinstance(other,ReadState) or self.created_at.astimezone(timezone.utc)!=other.created_at.astimezone(timezone.utc): raise ValueError('Different notifications')
        if self.unread: return other
        if other.unread: return self
        return self if self.read_at.astimezone(timezone.utc)<=other.read_at.astimezone(timezone.utc) else other

    def read_state(self,now):
        if now.utcoffset() is None: raise ValueError('Timezone required')
        return 'waiting' if now.astimezone(timezone.utc)<self.created_at.astimezone(timezone.utc) else 'unread' if self.unread or self.read_at.astimezone(timezone.utc)>now.astimezone(timezone.utc) else 'read'

    def summary(self,now):
        return {'state':self.read_state(now),'age_seconds':self.age_seconds(now),'read_latency_seconds':self.read_latency_seconds}

def read_inventory(states):
    if not isinstance(states,dict) or len(states)>1000 or any(not isinstance(k,str) or not k or not isinstance(v,ReadState) for k,v in states.items()): raise ValueError("Invalid notification inventory")
    return dict(states)

def read_state_counts(states,now):
    from collections import Counter
    return dict(Counter(v.read_state(now) for v in read_inventory(states).values()))

def read_unread_ids(states,now):
    return tuple(k for k,v in read_inventory(states).items() if v.read_state(now)=="unread")

def read_mark_many(states,identifiers,now):
    rows=read_inventory(states)
    if not isinstance(identifiers,(tuple,list)) or len(identifiers)>1000 or any(k not in rows for k in identifiers): raise ValueError("Invalid notification selection")
    for key in dict.fromkeys(identifiers): rows[key]=rows[key].mark_read(now)
    return rows

def read_clear_many(states,identifiers):
    rows=read_inventory(states)
    if not isinstance(identifiers,(tuple,list)) or len(identifiers)>1000 or any(k not in rows for k in identifiers): raise ValueError("Invalid notification selection")
    for key in dict.fromkeys(identifiers): rows[key]=rows[key].mark_unread()
    return rows

def read_overdue_ids(states,now,maximum):
    return tuple(k for k,v in read_inventory(states).items() if v.read_state(now)=="unread" and v.age_seconds(now)>=_read_threshold(maximum))

def _read_threshold(maximum):
    if not isinstance(maximum,timedelta) or maximum<timedelta(0): raise ValueError("Invalid unread threshold")
    return maximum.total_seconds()

def read_latency_report(states,now):
    from statistics import mean
    rows=[v.read_latency_seconds for v in read_inventory(states).values() if v.read_state(now)=="read"]
    return {"count":len(rows),"mean_seconds":mean(rows) if rows else None,"maximum_seconds":max(rows,default=None)}

def read_documents(states):
    return {k:v.as_dict() for k,v in read_inventory(states).items()}

def read_from_documents(rows):
    if not isinstance(rows,dict) or len(rows)>1000: raise ValueError("Invalid notification documents")
    return read_inventory({k:ReadState.from_dict(v) for k,v in rows.items()})

def read_merge_inventory(left,right):
    a,b=read_inventory(left),read_inventory(right)
    return read_inventory({**a,**{k:a[k].merge(v) if k in a else v for k,v in b.items()}})

from sqlalchemy import String,BigInteger,select,update,func,delete
from sqlalchemy.orm import Mapped,mapped_column
from .database import Model

class InboxReadRow(Model):
    __tablename__="pyweb_notification_read_states"
    recipient:Mapped[str]=mapped_column(String(128),primary_key=True)
    notification_id:Mapped[str]=mapped_column(String(128),primary_key=True)
    created:Mapped[int]=mapped_column(BigInteger)
    read_at:Mapped[int|None]=mapped_column(BigInteger,nullable=True)

class InboxReadStore:
    def __init__(self,db):self.db=db

    def identity(self,recipient,notification_id):
        if any(not isinstance(v,str) or not 1<=len(v)<=128 or any(ord(c)<32 for c in v) for v in (recipient,notification_id)):raise ValueError("Invalid notification identity")
        return recipient,notification_id

    def timestamp(self,value):
        if not isinstance(value,datetime) or value.utcoffset() is None:raise ValueError("Aware datetime required")
        value=int(value.timestamp())
        if not 0<=value<=253402300799:raise ValueError("Invalid timestamp")
        return value

    def create(self,recipient,notification_id,created):
        recipient,notification_id=self.identity(recipient,notification_id)
        with self.db.transaction() as s:s.add(InboxReadRow(recipient=recipient,notification_id=notification_id,created=self.timestamp(created),read_at=None))

    def get(self,recipient,notification_id):
        key=self.identity(recipient,notification_id)
        with self.db.transaction() as s:
            row=s.get(InboxReadRow,key)
            if row is None:return None
            return ReadState(datetime.fromtimestamp(row.created,timezone.utc),None if row.read_at is None else datetime.fromtimestamp(row.read_at,timezone.utc))

    def mark_read(self,recipient,notification_id,now):
        self.identity(recipient,notification_id);stamp=self.timestamp(now)
        with self.db.transaction() as s:
            return s.execute(update(InboxReadRow).where(InboxReadRow.recipient==recipient,InboxReadRow.notification_id==notification_id,InboxReadRow.created<=stamp,InboxReadRow.read_at.is_(None)).values(read_at=stamp)).rowcount==1

    def mark_unread(self,recipient,notification_id):
        self.identity(recipient,notification_id)
        with self.db.transaction() as s:
            return s.execute(update(InboxReadRow).where(InboxReadRow.recipient==recipient,InboxReadRow.notification_id==notification_id,InboxReadRow.read_at.is_not(None)).values(read_at=None)).rowcount==1

    def unread_count(self,recipient):
        self.identity(recipient,"validation")
        with self.db.transaction() as s:
            return s.scalar(select(func.count()).select_from(InboxReadRow).where(InboxReadRow.recipient==recipient,InboxReadRow.read_at.is_(None)))

    def unread_page(self,recipient,*,after="",limit=100):
        self.identity(recipient,"validation")
        if not isinstance(after,str) or len(after)>128 or type(limit) is not int or not 1<=limit<=500:raise ValueError("Invalid page")
        with self.db.transaction() as s:
            rows=tuple(s.scalars(select(InboxReadRow.notification_id).where(InboxReadRow.recipient==recipient,InboxReadRow.read_at.is_(None),InboxReadRow.notification_id>after).order_by(InboxReadRow.notification_id).limit(limit+1)))
        return {"ids":rows[:limit],"next":rows[limit-1] if len(rows)>limit else None}

    def mark_many(self,recipient,ids,now):
        if not isinstance(ids,(list,tuple)) or not 1<=len(ids)<=500 or any(not isinstance(i,str) for i in ids) or len(set(ids))!=len(ids):raise ValueError("Invalid selection")
        for i in ids:self.identity(recipient,i)
        stamp=self.timestamp(now)
        with self.db.transaction() as s:
            return s.execute(update(InboxReadRow).where(InboxReadRow.recipient==recipient,InboxReadRow.notification_id.in_(ids),InboxReadRow.created<=stamp,InboxReadRow.read_at.is_(None)).values(read_at=stamp)).rowcount

    def authorized_page(self,recipient,*,actor,authorize,**options):
        from .orm_tools import sync_call
        if actor is None or not callable(authorize) or sync_call(authorize,actor,recipient) is not True:raise PermissionError("Inbox denied")
        return self.unread_page(recipient,**options)

    def validate_selection(self,recipient,ids):
        if not isinstance(ids,(list,tuple)) or not 1<=len(ids)<=500 or any(not isinstance(v,str) for v in ids) or len(set(ids))!=len(ids):raise ValueError('Invalid selection')
        return tuple(self.identity(recipient,k)[1] for k in ids)

    def authorize_recipient(self,recipient,actor,authorize):
        from .orm_tools import sync_call
        self.identity(recipient,'validation')
        if actor is None or not callable(authorize) or sync_call(authorize,actor,recipient) is not True:raise PermissionError('Inbox denied')
        return recipient

    def authorized_mark_many(self,recipient,ids,now,*,actor,authorize):
        self.authorize_recipient(recipient,actor,authorize)
        return self.mark_many(recipient,self.validate_selection(recipient,ids),now)

    def mark_unread_many(self,recipient,ids):
        rows=self.validate_selection(recipient,ids)
        with self.db.transaction() as s:
            return s.execute(update(InboxReadRow).where(InboxReadRow.recipient==recipient,InboxReadRow.notification_id.in_(rows),InboxReadRow.read_at.is_not(None)).values(read_at=None)).rowcount

    def authorized_mark_unread_many(self,recipient,ids,*,actor,authorize):
        self.authorize_recipient(recipient,actor,authorize)
        return self.mark_unread_many(recipient,ids)

    def read_count(self,recipient):
        self.identity(recipient,'validation')
        with self.db.transaction() as s:
            return s.scalar(select(func.count()).select_from(InboxReadRow).where(InboxReadRow.recipient==recipient,InboxReadRow.read_at.is_not(None)))

    def read_page(self,recipient,*,after='',limit=100):
        self.identity(recipient,'validation')
        if not isinstance(after,str) or len(after)>128 or type(limit) is not int or not 1<=limit<=500:raise ValueError('Invalid page')
        with self.db.transaction() as s:
            rows=tuple(s.scalars(select(InboxReadRow.notification_id).where(InboxReadRow.recipient==recipient,InboxReadRow.read_at.is_not(None),InboxReadRow.notification_id>after).order_by(InboxReadRow.notification_id).limit(limit+1)))
        return {'ids':rows[:limit],'next':rows[limit-1] if len(rows)>limit else None}

    def authorized_read_page(self,recipient,*,actor,authorize,**options):
        self.authorize_recipient(recipient,actor,authorize)
        return self.read_page(recipient,**options)

    def inbox_counts(self,recipient):
        self.identity(recipient,'validation')
        with self.db.transaction() as s:
            counts=dict(s.execute(select(InboxReadRow.read_at.is_(None),func.count()).where(InboxReadRow.recipient==recipient).group_by(InboxReadRow.read_at.is_(None))).all())
        return {'unread':counts.get(True,0),'read':counts.get(False,0),'total':sum(counts.values())}

    def authorized_counts(self,recipient,*,actor,authorize):
        self.authorize_recipient(recipient,actor,authorize)
        return self.inbox_counts(recipient)
