"""Explicit one-use flash messages bound to authenticated browser sessions."""
from collections.abc import Mapping
import hmac
import json
import re
import time
from fastapi import HTTPException
from sqlalchemy import ForeignKey,String,Text,update,delete,select
from sqlalchemy.orm import Mapped,mapped_column
from .database import Model
from .security import BrowserSession,digest
from .http_json_body_strict import decode_strict_json
from .orm_tools import sync_call


class FlashEntry(Model):
    __tablename__='pyweb_session_flash'
    key:Mapped[str]=mapped_column(String(64),primary_key=True)
    session_id:Mapped[str]=mapped_column(ForeignKey('browser_sessions.digest',ondelete='CASCADE'),index=True)
    value:Mapped[str]=mapped_column(Text)


class SessionFlash:
    def __init__(self,sessions,*,max_entries=256,max_bytes=1048576):
        if type(max_entries) is not int or not 1<=max_entries<=1024 or type(max_bytes) is not int or not 1<=max_bytes<=8388608:
            raise ValueError("Invalid flash storage quota")
        self.sessions=sessions
        self.max_entries=max_entries
        self.max_bytes=max_bytes

    def _quota_rows(self,s,sid):
        rows=s.execute(select(FlashEntry.key,FlashEntry.value).where(FlashEntry.session_id==sid)
            .order_by(FlashEntry.key).limit(self.max_entries+1)).all()
        return rows

    def _capacity(self,s,sid,replacements):
        # Called only while holding the browser session write lock. Replacements
        # use encoded values; None represents deletion, not encoded JSON null.
        rows=self._quota_rows(s,sid)
        if len(rows)>self.max_entries:
            raise HTTPException(409,"Flash entry quota exceeded; remove existing entries",headers={"Cache-Control":"private, no-store"})
        projected={key:len(value.encode("utf-8")) for key,value in rows}
        for key,value in replacements.items():
            if value is None:projected.pop(key,None)
            else:projected[key]=len(value.encode("utf-8"))
        if len(projected)>self.max_entries or sum(projected.values())>self.max_bytes:
            raise HTTPException(409,"Flash storage quota exceeded",headers={"Cache-Control":"private, no-store"})

    def quota_status(self,request):
        with self.sessions.db.transaction() as s:
            sid=self._session(s,request)
            rows=self._quota_rows(s,sid)
            count=len(rows);size=sum(len(value.encode("utf-8")) for _,value in rows)
            truncated=count>self.max_entries
            return {"entries":count,"bytes":size,"max_entries":self.max_entries,"max_bytes":self.max_bytes,
                    "truncated":truncated,"over_quota":truncated or size>self.max_bytes}

    def _session(self,s,request,*,write=False):
        if request.headers.getlist('authorization'):
            raise HTTPException(401,'Browser session required')
        raw=self.sessions.request_token(request)
        if not raw:
            raise HTTPException(401,'Session required')
        if write and request.method in ('GET','HEAD','OPTIONS'):
            raise HTTPException(405,'Flash writes require an unsafe method')
        sid=digest(raw)
        # Serialize flash operations for one session and coordinate with logout.
        locked=s.execute(update(BrowserSession).where(BrowserSession.digest==sid,
            BrowserSession.expires>int(time.time())).values(expires=BrowserSession.expires)).rowcount
        if locked!=1:raise HTTPException(401,'Invalid session')
        row=s.get(BrowserSession,sid)
        if request.method not in ('GET','HEAD','OPTIONS'):
            tokens=request.headers.getlist('X-CSRF-Token')
            csrf=tokens[0] if len(tokens)==1 else ''
            if not re.fullmatch(r'[A-Za-z0-9_-]{43}',csrf) or not hmac.compare_digest(row.csrf,digest(csrf)):
                raise HTTPException(403,'Invalid CSRF token')
        return sid

    @staticmethod
    def _method(request,allowed):
        if request.method not in allowed:
            raise HTTPException(405,'Flash operation not allowed',headers={'Allow':', '.join(allowed),'Cache-Control':'private, no-store'})

    @staticmethod
    def _key(sid,name):
        if not isinstance(name,str) or not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_.-]{0,79}',name):
            raise ValueError('Invalid flash key')
        return digest('flash:'+sid+':'+name)

    def put(self,request,name,value):
        data=self._encode_value(value)
        with self.sessions.db.transaction() as s:
            sid=self._session(s,request,write=True)
            key=self._key(sid,name)
            self._capacity(s,sid,{key:data})
            row=s.get(FlashEntry,key)
            if row:row.value=data
            else:s.add(FlashEntry(key=key,session_id=sid,value=data))

    def peek(self,request,name,default=None):
        self._key('',name)
        with self.sessions.db.transaction() as s:
            sid=self._session(s,request)
            row=s.get(FlashEntry,self._key(sid,name))
            return self._decode_value(row.value) if row else default

    def pull(self,request,name,default=None):
        self._method(request,('GET','POST','PUT','PATCH','DELETE'))
        self._key('',name)
        with self.sessions.db.transaction() as s:
            sid=self._session(s,request)
            row=s.get(FlashEntry,self._key(sid,name))
            if not row:return default
            value=self._decode_value(row.value)
            s.delete(row)
            return value

    def forget(self,request,name):
        self._key('',name)
        with self.sessions.db.transaction() as s:
            sid=self._session(s,request,write=True)
            return bool(s.execute(delete(FlashEntry).where(FlashEntry.key==self._key(sid,name))).rowcount)

    def pull_if(self,request,name,predicate,default=None):
        self._method(request,('GET','POST'))
        self._key('',name)
        if not callable(predicate):raise TypeError('Expected flash predicate')
        with self.sessions.db.transaction() as s:
            sid=self._session(s,request)
            row=s.get(FlashEntry,self._key(sid,name))
            if row is None:return default
            value=self._decode_value(row.value)
            if sync_call(predicate,value) is not True:return default
            s.delete(row)
            return value


    def put_many(self, request, values):
        """Write a bounded group of flash entries in one transaction."""
        if not isinstance(values, Mapping) or not 1 <= len(values) <= 32:
            raise ValueError('Expected 1 to 32 flash entries')
        encoded = {}
        total = 0
        for name, value in values.items():
            self._key('', name)
            data = self._encode_value(value)
            size = len(data.encode('utf-8'))
            total += size
            if size > 8192 or total > 32768:
                raise ValueError('Flash value budget exceeded')
            encoded[name] = data
        with self.sessions.db.transaction() as s:
            sid = self._session(s, request, write=True)
            self._capacity(s,sid,{self._key(sid,name):data for name,data in encoded.items()})
            for name, data in encoded.items():
                key = self._key(sid, name)
                row = s.get(FlashEntry, key)
                if row is None:
                    s.add(FlashEntry(key=key, session_id=sid, value=data))
                else:
                    row.value = data

    def pull_many(self, request, names):
        """Consume present keys atomically; missing keys are omitted."""
        self._method(request,('GET','POST'))
        if not isinstance(names, (list, tuple)) or not 1 <= len(names) <= 32:
            raise ValueError('Expected 1 to 32 flash keys')
        for name in names:
            self._key('', name)
        if len(set(names)) != len(names):
            raise ValueError('Duplicate flash key')
        with self.sessions.db.transaction() as s:
            sid = self._session(s, request)
            keys = {name: self._key(sid, name) for name in names}
            rows = {row.key: row for row in s.scalars(select(FlashEntry).where(
                FlashEntry.session_id == sid, FlashEntry.key.in_(keys.values())))}
            self._read_budget(row.value for row in rows.values())
            result = {}
            for name, key in keys.items():
                row = rows.get(key)
                if row is not None:
                    result[name] = self._decode_value(row.value)
                    s.delete(row)
            return result


    def _selection(self,names):
        if not isinstance(names,(tuple,list)) or not 1<=len(names)<=32:
            raise ValueError('Expected 1 to 32 flash keys')
        for name in names: self._key('',name)
        if len(set(names))!=len(names): raise ValueError('Duplicate flash key')
        return tuple(names)

    def _encode_value(self,value):
        # Reject oversized or cyclic structures before JSON allocates a large buffer.
        from math import isfinite
        nodes=0;size=0
        ancestors=set()
        def add(amount):
            nonlocal size
            size+=amount
            if size>8192:raise ValueError("Flash value budget exceeded")
        def text(value):
            if len(value)>8192:raise ValueError("Flash string exceeds budget")
            try:add(len(json.dumps(value,ensure_ascii=False).encode("utf-8")))
            except UnicodeError:raise ValueError("Invalid flash string") from None
        def validate(item,depth):
            nonlocal nodes
            nodes+=1
            if depth>32 or nodes>4096:raise ValueError("Flash structure exceeds budget")
            kind=type(item)
            if kind in (dict,list):
                if id(item) in ancestors:raise ValueError("Cyclic flash value")
                if len(item)>4096:raise ValueError("Flash structure exceeds budget")
                ancestors.add(id(item))
                try:
                    add(2+max(0,len(item)-1))
                    if kind is dict:
                        for key,child in item.items():
                            if type(key) is not str:raise ValueError("Flash keys must be strings")
                            nodes+=1
                            if nodes>4096:raise ValueError("Flash structure exceeds budget")
                            text(key);add(1);validate(child,depth+1)
                    else:
                        for child in item:validate(child,depth+1)
                finally:ancestors.remove(id(item))
            elif kind is str:text(item)
            elif kind is int:
                if item.bit_length()>12000:raise ValueError("Flash integer exceeds budget")
                add(len(str(item)))
            elif kind is float:
                if not isfinite(item):raise ValueError("Invalid flash number")
                add(len(json.dumps(item,allow_nan=False)))
            elif kind is bool:add(4 if item else 5)
            elif item is None:add(4)
            else:raise ValueError("Expected JSON flash value")
        validate(value,0)
        try:
            data=json.dumps(value,ensure_ascii=False,allow_nan=False,separators=(',',':'))
            self._decode_value(data)
        except (UnicodeError,RecursionError,TypeError):raise ValueError("Invalid flash value") from None
        return data

    def _decode_value(self,data):
        if not isinstance(data,str) or len(data)>8192:raise ValueError("Invalid flash value")
        return decode_strict_json(data.encode("utf-8"),max_bytes=8192)

    def has(self,request,name):
        self._key('',name)
        with self.sessions.db.transaction() as s:
            sid=self._session(s,request)
            return s.get(FlashEntry,self._key(sid,name)) is not None

    def peek_many(self,request,names):
        names=self._selection(names)
        with self.sessions.db.transaction() as s:
            sid=self._session(s,request)
            keys={name:self._key(sid,name) for name in names}
            rows={row.key:row.value for row in s.scalars(select(FlashEntry).where(
                FlashEntry.session_id==sid,FlashEntry.key.in_(keys.values())))}
            self._read_budget(rows.values())
            return {name:self._decode_value(rows[key]) for name,key in keys.items() if key in rows}

    def existing_names(self,request,names):
        return tuple(self.peek_many(request,names))

    def missing_names(self,request,names):
        names=self._selection(names)
        present=self.peek_many(request,names)
        return tuple(name for name in names if name not in present)

    def count(self,request):
        from sqlalchemy import func
        with self.sessions.db.transaction() as s:
            sid=self._session(s,request)
            return s.scalar(select(func.count()).select_from(FlashEntry).where(FlashEntry.session_id==sid))

    def clear(self,request):
        with self.sessions.db.transaction() as s:
            sid=self._session(s,request,write=True)
            return s.execute(delete(FlashEntry).where(FlashEntry.session_id==sid)).rowcount

    def forget_many(self,request,names):
        names=self._selection(names)
        with self.sessions.db.transaction() as s:
            sid=self._session(s,request,write=True)
            return s.execute(delete(FlashEntry).where(FlashEntry.session_id==sid,
                FlashEntry.key.in_([self._key(sid,name) for name in names]))).rowcount

    def put_if_missing(self,request,name,value):
        data=self._encode_value(value)
        with self.sessions.db.transaction() as s:
            sid=self._session(s,request,write=True)
            key=self._key(sid,name)
            if s.get(FlashEntry,key) is not None: return False
            self._capacity(s,sid,{key:data})
            s.add(FlashEntry(key=key,session_id=sid,value=data))
            return True

    def compare_and_swap(self,request,name,expected,value):
        from .json_serialization import json_equal
        data=self._encode_value(value)
        self._encode_value(expected)
        with self.sessions.db.transaction() as s:
            sid=self._session(s,request,write=True)
            row=s.get(FlashEntry,self._key(sid,name))
            if row is None or not json_equal(self._decode_value(row.value),expected): return False
            self._capacity(s,sid,{row.key:data})
            row.value=data
            return True

    def pull_first(self,request,names):
        self._method(request,('GET','POST'))
        names=self._selection(names)
        with self.sessions.db.transaction() as s:
            sid=self._session(s,request)
            for name in names:
                row=s.get(FlashEntry,self._key(sid,name))
                if row is not None:
                    value=self._decode_value(row.value)
                    s.delete(row)
                    return name,value
            return None


    @staticmethod
    def _read_budget(values):
        total=0
        for value in values:
            if not isinstance(value,str):raise ValueError("Invalid flash value")
            total+=len(value.encode("utf-8"))
            if total>32768:raise ValueError("Flash snapshot exceeds budget")
