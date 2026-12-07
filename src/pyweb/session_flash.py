"""Explicit one-use flash messages bound to authenticated browser sessions."""
import hmac
import json
import re
import time
from fastapi import HTTPException
from sqlalchemy import ForeignKey,String,Text,update,delete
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
