"""Signed offset continuations for scoped SQLite Scout model search."""
import hashlib
import hmac
import json
import re
import sqlite3
from fastapi import APIRouter,Depends,HTTPException,Query,Response
from sqlalchemy.exc import SQLAlchemyError
from .orm_tools import sync_call
from .scout_sqlite_fts import literal_query,search_page
from .scout_sqlite_model_search import SQLiteModelSearch
from .security import Signer

_PRIVATE={"Cache-Control":"private, no-store"}
_PURPOSE="scout-search-continuation-v1"

class SearchCursorError(ValueError):
    pass

class SignedSearchPages:
    """The index must already be dedicated to the authorization boundary.

    Signed cursors are not encrypted; candidate offsets remain observable.
    Revision is an application-supplied generation, not an index snapshot.
    Every page rechecks the current search and record authorization policies.
    """
    def __init__(self,service,key,*,namespace,scope,revision=lambda:"1",ttl=300,scan_budget=500,batch_size=100):
        if not isinstance(service,SQLiteModelSearch) or not callable(scope) or not callable(revision):
            raise TypeError("Expected search service and scope policies")
        if not isinstance(namespace,str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,128}",namespace):
            raise ValueError("Invalid search namespace")
        if type(ttl) is not int or not 1<=ttl<=3600 or type(scan_budget) is not int or not 100<=scan_budget<=1000 or type(batch_size) is not int or not 1<=batch_size<=100:
            raise ValueError("Invalid cursor policy")
        self.service=service;self.signer=Signer(key);self.namespace=namespace
        self.scope=scope;self.revision=revision;self.ttl=ttl
        self.scan_budget=scan_budget;self.batch_size=batch_size

    @staticmethod
    def _label(value):
        if not isinstance(value,str) or not 1<=len(value.encode())<=512 or any(ord(c)<32 or ord(c)==127 for c in value):
            raise ValueError("Invalid scope or revision")
        return value

    def _binding(self,principal,query,limit):
        if principal is None or sync_call(self.service.authorize,principal) is not True:
            raise PermissionError("Search denied")
        try:
            search_page(limit,0)
            normalized=literal_query(query)
        except (ValueError,UnicodeError) as exc:
            raise SearchCursorError("Invalid search query or page") from exc
        scope=self._label(sync_call(self.scope,principal))
        revision=self._label(sync_call(self.revision))
        raw=json.dumps([self.namespace,scope,revision,normalized,limit,self.scan_budget,self.batch_size],
                       ensure_ascii=False,separators=(",",":")).encode()
        # Keyed binding prevents offline guessing of low-entropy scopes.
        return hmac.new(self.signer.key,raw,hashlib.sha256).hexdigest()

    def _offset(self,binding,cursor,limit):
        if cursor is None:return 0
        if not isinstance(cursor,str) or not 1<=len(cursor)<=2048:raise SearchCursorError("Invalid search cursor")
        try:
            claims=self.signer.verify_for(_PURPOSE,cursor)
            if not isinstance(claims,list) or len(claims)!=2 or not isinstance(claims[0],str) or not hmac.compare_digest(claims[0],binding):
                raise ValueError("Cursor binding mismatch")
            return search_page(limit,claims[1])[1]
        except (ValueError,TypeError,UnicodeError):
            raise SearchCursorError("Invalid or expired search cursor") from None

    def page(self,principal,query,*,limit=20,cursor=None):
        binding=self._binding(principal,query,limit)
        offset=self._offset(binding,cursor,limit)
        row=self.service.filled_page(principal,query,limit=limit,offset=offset,
                                     scan_budget=self.scan_budget,batch_size=self.batch_size)
        following=row["next_offset"]
        if following is not None:
            search_page(limit,following)
            if following<=offset:raise RuntimeError("Search cursor did not progress")
        # Recheck revision and scope before exposing a result from a changed generation.
        if not hmac.compare_digest(binding,self._binding(principal,query,limit)):
            raise SearchCursorError("Search scope changed; restart search")
        return {"items":row["items"],"returned":row["returned"],"limit":limit,
                "next_cursor":None if following is None else self.signer.sign_for(_PURPOSE,[binding,following],ttl=self.ttl)}

    def pages(self,principal,query,*,limit=20,cursor=None,maximum_pages=100):
        if type(maximum_pages) is not int or not 1<=maximum_pages<=1000:
            raise ValueError("Invalid page budget")
        for _ in range(maximum_pages):
            row=self.page(principal,query,limit=limit,cursor=cursor)
            yield row
            cursor=row["next_cursor"]
            if cursor is None:return
        raise ValueError("Search page budget exceeded")

    def collect(self,principal,query,*,maximum=1000,**options):
        if type(maximum) is not int or not 1<=maximum<=10000:raise ValueError("Invalid row budget")
        result=[]
        for page in self.pages(principal,query,**options):
            if len(result)+len(page["items"])>maximum:raise ValueError("Search row budget exceeded")
            result.extend(page["items"])
        return result

    def router(self,current_user,*,path="/search/cursor"):
        if not callable(current_user) or not isinstance(path,str) or not path.startswith("/") or path.startswith("//"):
            raise ValueError("Invalid route")
        router=APIRouter()
        @router.get(path)
        def search(response:Response,q:str=Query(min_length=1,max_length=256),
                   limit:int=Query(20,ge=1,le=100),cursor:str|None=Query(None,max_length=2048),
                   user=Depends(current_user)):
            try:result=self.page(user,q,limit=limit,cursor=cursor)
            except PermissionError:raise HTTPException(403,"Search denied",headers=_PRIVATE) from None
            except SearchCursorError:raise HTTPException(422,"Invalid or expired search cursor",headers=_PRIVATE) from None
            except (sqlite3.Error,SQLAlchemyError,ValueError,TypeError,KeyError,RuntimeError):
                raise HTTPException(502,"Search provider unavailable",headers=_PRIVATE) from None
            response.headers.update(_PRIVATE)
            return result
        return router
