"""Bounded per-context SQL repetition diagnostics, without SQL or parameter logs.

Fingerprints match exact driver statement text, not normalized SQL semantics.
Use a private, process-local key or supply a reviewed shared diagnostic key.
This observes execution attempts, including failed queries and executemany.
"""
from collections import Counter
from contextlib import contextmanager
from contextvars import ContextVar
from hashlib import sha256
from hmac import digest
from threading import RLock
import secrets
from sqlalchemy import event
from sqlalchemy.engine import Engine


class QueryProfile:
    def __init__(self,capacity,max_statement_chars,key):
        self._counts=Counter()
        self._capacity,self._max_chars,self._key=capacity,max_statement_chars,key
        self._lock=RLock()
        self._active=True
        self._total=self._overflow=self._oversize=self._many=0

    def observe(self,statement,executemany):
        with self._lock:
            if not self._active:return
            self._total+=1
            self._many+=bool(executemany)
            if not isinstance(statement,str) or len(statement)>self._max_chars:
                self._oversize+=1
                return
            try:raw=statement.encode("utf-8")
            except UnicodeError:
                self._oversize+=1
                return
            fingerprint=digest(self._key,raw,sha256).hex()
            if fingerprint not in self._counts and len(self._counts)>=self._capacity:
                self._overflow+=1
                return
            self._counts[fingerprint]+=1

    def close(self):
        with self._lock:
            self._active=False
            self._key=None

    def report(self,*,minimum=2):
        if type(minimum) is not int or not 1<=minimum<=100000:
            raise ValueError("Invalid repetition threshold")
        with self._lock:
            rows=sorted(((key,count) for key,count in self._counts.items() if count>=minimum),
                        key=lambda row:(-row[1],row[0]))
            return {"attempts":self._total,"executemany":self._many,
                    "tracked_patterns":len(self._counts),"untracked_attempts":self._overflow,
                    "oversize_attempts":self._oversize,"active":self._active,
                    "repeated":[{"fingerprint":key,"count":count} for key,count in rows]}


class QueryRepetitionProfiler:
    def __init__(self,engine,*,capacity=128,max_statement_chars=16384,key=None):
        if not isinstance(engine,Engine):raise TypeError("Expected synchronous engine")
        if (type(capacity) is not int or not 1<=capacity<=10000
                or type(max_statement_chars) is not int or not 1<=max_statement_chars<=1048576):
            raise ValueError("Invalid query profiler limits")
        key=secrets.token_bytes(32) if key is None else key
        if type(key) is not bytes or not 32<=len(key)<=128:raise ValueError("Invalid diagnostic key")
        self._engine,self._key=engine,key
        self._capacity,self._max_chars=capacity,max_statement_chars
        self._context=ContextVar("query_repetition_profile",default=None)
        self._closed=False
        self._listener=self._observe
        event.listen(engine,"before_cursor_execute",self._listener)

    def _observe(self,conn,cursor,statement,parameters,context,executemany):
        profile=self._context.get()
        if profile is not None:profile.observe(statement,executemany)

    @contextmanager
    def scope(self):
        if self._closed:raise RuntimeError("Profiler closed")
        profile=QueryProfile(self._capacity,self._max_chars,self._key)
        token=self._context.set(profile)
        try:yield profile
        finally:
            profile.close()
            self._context.reset(token)

    def close(self):
        if not self._closed:
            event.remove(self._engine,"before_cursor_execute",self._listener)
            self._closed=True
            self._key=None
