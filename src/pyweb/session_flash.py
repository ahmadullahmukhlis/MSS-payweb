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


class FlashEntry(Model):
    __tablename__='pyweb_session_flash'
    key:Mapped[str]=mapped_column(String(64),primary_key=True)
    session_id:Mapped[str]=mapped_column(ForeignKey('browser_sessions.digest',ondelete='CASCADE'),index=True)
    value:Mapped[str]=mapped_column(Text)


class SessionFlash:
    def __init__(self,sessions):
        self.sessions=sessions

    def _session(self,s,request,*,write=False):
        raw=request.cookies.get(self.sessions.cookie,'')
        if not raw or len(raw)>256:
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
            csrf=request.headers.get('X-CSRF-Token','')
            if not csrf or len(csrf)>256 or not hmac.compare_digest(row.csrf,digest(csrf)):
                raise HTTPException(403,'Invalid CSRF token')
        return sid

    @staticmethod
    def _key(sid,name):
        if not isinstance(name,str) or not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_.-]{0,79}',name):
            raise ValueError('Invalid flash key')
        return digest('flash:'+sid+':'+name)

    def put(self,request,name,value):
        data=json.dumps(value,ensure_ascii=False,allow_nan=False,separators=(',',':'))
        if len(data.encode('utf-8'))>8192:raise ValueError('Flash value too large')
        with self.sessions.db.transaction() as s:
            sid=self._session(s,request,write=True)
            key=self._key(sid,name)
            row=s.get(FlashEntry,key)
            if row:row.value=data
            else:s.add(FlashEntry(key=key,session_id=sid,value=data))

    def peek(self,request,name,default=None):
        with self.sessions.db.transaction() as s:
            sid=self._session(s,request)
            row=s.get(FlashEntry,self._key(sid,name))
            return json.loads(row.value) if row else default

    def pull(self,request,name,default=None):
        if request.method=='HEAD':
            raise HTTPException(405,'HEAD cannot consume flash data')
        with self.sessions.db.transaction() as s:
            sid=self._session(s,request)
            row=s.get(FlashEntry,self._key(sid,name))
            if not row:return default
            value=json.loads(row.value)
            s.delete(row)
            return value

    def forget(self,request,name):
        with self.sessions.db.transaction() as s:
            sid=self._session(s,request,write=True)
            return bool(s.execute(delete(FlashEntry).where(FlashEntry.key==self._key(sid,name))).rowcount)

    def pull_if(self,request,name,predicate,default=None):
        if request.method!='GET':raise HTTPException(405,'Conditional flash reads require GET')
        with self.sessions.db.transaction() as s:
            sid=self._session(s,request)
            row=s.get(FlashEntry,self._key(sid,name))
            if row is None:return default
            value=json.loads(row.value)
            if predicate(value) is not True:return default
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
            data = json.dumps(value, ensure_ascii=False, allow_nan=False,
                              separators=(',', ':'))
            size = len(data.encode('utf-8'))
            total += size
            if size > 8192 or total > 32768:
                raise ValueError('Flash value budget exceeded')
            encoded[name] = data
        with self.sessions.db.transaction() as s:
            sid = self._session(s, request, write=True)
            for name, data in encoded.items():
                key = self._key(sid, name)
                row = s.get(FlashEntry, key)
                if row is None:
                    s.add(FlashEntry(key=key, session_id=sid, value=data))
                else:
                    row.value = data

    def pull_many(self, request, names):
        """Consume present keys atomically; missing keys are omitted."""
        if request.method != 'GET':
            raise HTTPException(405, 'Batch flash reads require GET')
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
            result = {}
            for name, key in keys.items():
                row = rows.get(key)
                if row is not None:
                    result[name] = json.loads(row.value)
                    s.delete(row)
            return result


    def _selection(self,names):
        if not isinstance(names,(tuple,list)) or not 1<=len(names)<=32:
            raise ValueError('Expected 1 to 32 flash keys')
        for name in names: self._key('',name)
        if len(set(names))!=len(names): raise ValueError('Duplicate flash key')
        return tuple(names)

    def _encode_value(self,value):
        data=json.dumps(value,ensure_ascii=False,allow_nan=False,separators=(',',':'))
        if len(data.encode('utf-8'))>8192: raise ValueError('Flash value too large')
        return data

    def has(self,request,name):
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
            return {name:json.loads(rows[key]) for name,key in keys.items() if key in rows}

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
            s.add(FlashEntry(key=key,session_id=sid,value=data))
            return True

    def compare_and_swap(self,request,name,expected,value):
        from .json_serialization import json_equal
        data=self._encode_value(value)
        self._encode_value(expected)
        with self.sessions.db.transaction() as s:
            sid=self._session(s,request,write=True)
            row=s.get(FlashEntry,self._key(sid,name))
            if row is None or not json_equal(json.loads(row.value),expected): return False
            row.value=data
            return True

    def pull_first(self,request,names):
        if request.method!='GET': raise HTTPException(405,'Flash reads require GET')
        names=self._selection(names)
        with self.sessions.db.transaction() as s:
            sid=self._session(s,request)
            for name in names:
                row=s.get(FlashEntry,self._key(sid,name))
                if row is not None:
                    value=json.loads(row.value)
                    s.delete(row)
                    return name,value
            return None
