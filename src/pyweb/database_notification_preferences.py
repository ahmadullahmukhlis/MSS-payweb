"""Durable recipient notification preferences for the conditional update API."""
import json,re
from sqlalchemy import String,Text,update,delete
from sqlalchemy.orm import Mapped,mapped_column
from sqlalchemy.exc import IntegrityError
from .database import Model
from .notification_preference_policy import NotificationPreferences,preference_digest
from .http_json_body_strict import decode_strict_json

class NotificationPreferenceRow(Model):
    __tablename__="pyweb_notification_preferences"
    recipient:Mapped[str]=mapped_column(String(128),primary_key=True)
    document:Mapped[str]=mapped_column(Text)
    version:Mapped[str]=mapped_column(String(64))

class DatabaseNotificationPreferences:
    def __init__(self,db,*,default):
        if not isinstance(default,NotificationPreferences):raise TypeError("Explicit default preferences required")
        self.db=db
        self.default,self._default_document,self._default_version=self._encode(default)

    @staticmethod
    def _identity(recipient):
        if not isinstance(recipient,str) or not 1<=len(recipient)<=128 or any(ord(c)<32 or ord(c)==127 for c in recipient):
            raise ValueError("Invalid notification recipient")
        return recipient

    @staticmethod
    def _encode(value):
        if not isinstance(value,NotificationPreferences):value=NotificationPreferences.from_dict(value)
        for name in value.enabled|value.muted_topics:
            if not re.fullmatch(r"[A-Za-z0-9_.:-]{1,80}",name):raise ValueError("Invalid preference name")
        raw=json.dumps(value.as_dict(),sort_keys=True,separators=(",",":"),ensure_ascii=False)
        if len(raw.encode())>65536:raise ValueError("Preference document exceeds budget")
        return value,raw,preference_digest(value)

    def load(self,recipient):
        recipient=self._identity(recipient)
        with self.db.transaction() as s:
            row=s.get(NotificationPreferenceRow,recipient)
            if row is None:return self.default
            value,_,version=self._encode(NotificationPreferences.from_dict(decode_strict_json(row.document.encode(),max_bytes=65536,max_depth=4,max_nodes=3000)))
            if row.version!=version:raise ValueError("Invalid stored preference version")
            return value

    def save(self,recipient,expected,document):
        recipient=self._identity(recipient)
        if not isinstance(expected,str) or not re.fullmatch(r"[a-f0-9]{64}",expected):raise ValueError("Invalid preference version")
        _,raw,version=self._encode(document)
        try:
            with self.db.transaction() as s:
                count=s.execute(update(NotificationPreferenceRow).where(NotificationPreferenceRow.recipient==recipient,NotificationPreferenceRow.version==expected).values(document=raw,version=version)).rowcount
                if count==1:return True
                if expected!=self._default_version or s.get(NotificationPreferenceRow,recipient) is not None:return False
                s.add(NotificationPreferenceRow(recipient=recipient,document=raw,version=version));s.flush()
            return True
        except IntegrityError:return False

    def reset(self,recipient,expected):
        return self.save(recipient,expected,self.default.as_dict())

    def delete(self,recipient,expected):
        recipient=self._identity(recipient)
        if not isinstance(expected,str) or not re.fullmatch(r"[a-f0-9]{64}",expected):raise ValueError("Invalid preference version")
        with self.db.transaction() as s:
            return s.execute(delete(NotificationPreferenceRow).where(NotificationPreferenceRow.recipient==recipient,NotificationPreferenceRow.version==expected)).rowcount==1
