"""Transactional extensions using the existing session and CSRF guards."""
from .session_flash import SessionFlash,FlashEntry
from .json_serialization import json_equal
from .orm_tools import sync_call
from fastapi import HTTPException
from collections.abc import Mapping
from dataclasses import dataclass
import json
from sqlalchemy import select

@dataclass(frozen=True)
class FlashChange:
    name:str
    expected:object
    value:object=None
    remove:bool=False

class TransactionalFlash(SessionFlash):
    def transition_plan(self,changes):
        if not isinstance(changes,(list,tuple)) or not 1<=len(changes)<=32 or any(not isinstance(c,FlashChange) or type(c.remove) is not bool for c in changes):
            raise ValueError("Invalid flash change batch")
        self._selection([c.name for c in changes])
        result=[];total=0
        for c in changes:
            expected=self._encode_value(c.expected)
            replacement=None if c.remove else self._encode_value(c.value)
            total+=len(expected.encode("utf-8"))+(0 if replacement is None else len(replacement.encode("utf-8")))
            if total>32768:raise ValueError("Flash batch exceeds budget")
            result.append((c.name,self._decode_value(expected),replacement))
        return tuple(result)

    def compare_batch(self,request,changes):
        plan=self.transition_plan(changes)
        with self.sessions.db.transaction() as s:
            sid=self._session(s,request,write=True)
            selected=[]
            for name,expected,replacement in plan:
                row=s.get(FlashEntry,self._key(sid,name))
                if row is None or not json_equal(self._decode_value(row.value),expected):return False
                selected.append((row,replacement))
            if any(replacement is not None for _,replacement in selected):
                self._capacity(s,sid,{row.key:replacement for row,replacement in selected})
            for row,replacement in selected:
                if replacement is None:s.delete(row)
                else:row.value=replacement
            return True

    def require_batch(self,request,changes):
        if not self.compare_batch(request,changes):raise HTTPException(409,"Flash state changed",headers={"Cache-Control":"no-store"})
        return True

    def delete_if_equal(self,request,name,expected):
        return self.compare_batch(request,[FlashChange(name,expected,remove=True)])

    def replace_if_equal(self,request,expected,replacements):
        if not isinstance(expected,Mapping) or not isinstance(replacements,Mapping) or expected.keys()!=replacements.keys():raise ValueError("Expected matching flash keys")
        return self.compare_batch(request,[FlashChange(name,expected[name],value) for name,value in replacements.items()])

    def put_all_if_missing(self,request,values):
        if not isinstance(values,Mapping):raise ValueError("Expected flash values")
        names=self._selection(list(values))
        encoded={name:self._encode_value(values[name]) for name in names}
        if sum(len(v.encode("utf-8")) for v in encoded.values())>32768:raise ValueError("Flash batch exceeds budget")
        with self.sessions.db.transaction() as s:
            sid=self._session(s,request,write=True)
            keys={name:self._key(sid,name) for name in names}
            if any(s.get(FlashEntry,key) is not None for key in keys.values()):return False
            self._capacity(s,sid,{keys[name]:encoded[name] for name in names})
            s.add_all([FlashEntry(key=keys[name],session_id=sid,value=encoded[name]) for name in names])
            return True

    def pull_all_present(self,request,names):
        self._method(request,("GET","POST"))
        names=self._selection(names)
        with self.sessions.db.transaction() as s:
            sid=self._session(s,request)
            rows={name:s.get(FlashEntry,self._key(sid,name)) for name in names}
            if any(row is None for row in rows.values()):return None
            result={name:self._decode_value(row.value) for name,row in rows.items()}
            if sum(len(row.value.encode("utf-8")) for row in rows.values())>32768:raise ValueError("Flash batch exceeds budget")
            for row in rows.values():s.delete(row)
            return result

    def pull_when(self,request,names,condition):
        self._method(request,("GET","POST"))
        if not callable(condition):raise TypeError("Expected condition")
        names=self._selection(names)
        with self.sessions.db.transaction() as s:
            sid=self._session(s,request)
            rows={name:s.get(FlashEntry,self._key(sid,name)) for name in names}
            if any(row is None for row in rows.values()):return None
            if sum(len(row.value.encode("utf-8")) for row in rows.values())>32768:raise ValueError("Flash batch exceeds budget")
            values={name:self._decode_value(row.value) for name,row in rows.items()}
            # Callback is trusted application code; it receives a separate snapshot.
            if sync_call(condition,json.loads(json.dumps(values))) is not True:return None
            for row in rows.values():s.delete(row)
            return values

    def rename_if_missing(self,request,source,destination):
        self._selection([source,destination])
        with self.sessions.db.transaction() as s:
            sid=self._session(s,request,write=True)
            a,b=self._key(sid,source),self._key(sid,destination)
            row=s.get(FlashEntry,a)
            if row is None or s.get(FlashEntry,b) is not None:return False
            self._capacity(s,sid,{a:None,b:row.value})
            s.add(FlashEntry(key=b,session_id=sid,value=row.value));s.delete(row)
            return True

    def copy_if_missing(self,request,source,destination):
        self._selection([source,destination])
        with self.sessions.db.transaction() as s:
            sid=self._session(s,request,write=True)
            a,b=self._key(sid,source),self._key(sid,destination)
            row=s.get(FlashEntry,a)
            if row is None or s.get(FlashEntry,b) is not None:return False
            self._capacity(s,sid,{b:row.value})
            s.add(FlashEntry(key=b,session_id=sid,value=row.value))
            return True


@dataclass(frozen=True)
class FlashStateChange:
    name:str
    exists:bool
    expected:object=None
    value:object=None
    remove:bool=False


class ConditionalFlash(TransactionalFlash):
    """Mix missing-key insertion with existing-value updates/deletions."""
    def state_plan(self,changes):
        if not isinstance(changes,(tuple,list)) or not 1<=len(changes)<=32:
            raise ValueError("Invalid state changes")
        if any(not isinstance(c,FlashStateChange) or type(c.exists) is not bool or
                type(c.remove) is not bool or not c.exists and (c.remove or c.expected is not None)
                or c.remove and c.value is not None for c in changes):
            raise ValueError("Invalid flash state transition")
        self._selection([c.name for c in changes])
        result=[];total=0
        for change in changes:
            expected=self._encode_value(change.expected) if change.exists else None
            replacement=None if change.remove else self._encode_value(change.value)
            total+=sum(len(v.encode("utf-8")) for v in (expected,replacement) if v is not None)
            if total>32768:raise ValueError("Flash state budget exceeded")
            result.append((change.name,change.exists,
                self._decode_value(expected) if change.exists else None,replacement))
        return tuple(result)

    def _state_rows(self,session,sid,plan):
        keys={name:self._key(sid,name) for name,_,_,_ in plan}
        rows={row.key:row for row in session.scalars(
            select(FlashEntry).where(
                FlashEntry.session_id==sid,FlashEntry.key.in_(keys.values())))}
        total=0;result=[]
        for name,exists,expected,replacement in plan:
            row=rows.get(keys[name])
            if row is not None:
                total+=len(row.value.encode("utf-8"))
                if total>32768:raise ValueError("Flash snapshot exceeds budget")
            value=None if row is None else self._decode_value(row.value)
            matches=(row is not None)==exists and (not exists or json_equal(value,expected))
            result.append((name,keys[name],row,matches,replacement))
        return result

    def preview_states(self,request,changes):
        plan=self.state_plan(changes)
        with self.sessions.db.transaction() as session:
            sid=self._session(session,request)
            rows=self._state_rows(session,sid,plan)
            return {"ready":all(r[3] for r in rows),
                    "changes":tuple({"name":name,"present":row is not None,"matches":matches}
                          for name,_,row,matches,_ in rows)}

    def compare_states(self,request,changes):
        plan=self.state_plan(changes)
        with self.sessions.db.transaction() as session:
            sid=self._session(session,request,write=True)
            rows=self._state_rows(session,sid,plan)
            if not all(r[3] for r in rows):return False
            if any(replacement is not None for _,_,_,_,replacement in rows):
                self._capacity(session,sid,{key:replacement for _,key,_,_,replacement in rows})
            for name,key,row,matches,replacement in rows:
                if row is None:
                    session.add(FlashEntry(key=key,session_id=sid,value=replacement))
                elif replacement is None:session.delete(row)
                else:row.value=replacement
            return True

    def require_states(self,request,changes):
        if not self.compare_states(request,changes):
            raise HTTPException(409,"Flash state changed",headers={"Cache-Control":"no-store"})
        return True
