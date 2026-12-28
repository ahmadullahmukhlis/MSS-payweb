"""Dependency-ordered, reproducible application seeders in a single transaction.

Seed callbacks are trusted application code: use the provided session, do not
commit or perform external side effects. This is not an idempotency ledger.
"""
from dataclasses import dataclass
from types import MappingProxyType
from random import Random
from hashlib import sha256
import re
from inspect import iscoroutinefunction
from collections.abc import Mapping
from .database import Database

def _sync_callback(fn):
    return callable(fn) and not iscoroutinefunction(fn) and not iscoroutinefunction(getattr(fn,"__call__",None))

class _SimulationRollback(Exception):
    pass
from .orm_tools import sync_call

_NAME=re.compile(r"[A-Za-z][A-Za-z0-9_.-]{0,79}")


@dataclass(frozen=True)
class Seeder:
    name:str
    run:object
    requires:tuple=()

    def __post_init__(self):
        if (not isinstance(self.name,str) or not _NAME.fullmatch(self.name)
                or not _sync_callback(self.run) or not isinstance(self.requires,tuple)
                or len(self.requires)>100 or any(not isinstance(n,str) or not _NAME.fullmatch(n) for n in self.requires)
                or len(set(self.requires))!=len(self.requires)):
            raise ValueError("Invalid seeder")


class SeedPlan:
    def __init__(self,seeders):
        from itertools import islice
        if isinstance(seeders,(str,bytes,Mapping)):raise ValueError("Invalid seed inventory")
        try:entries=tuple(islice(iter(seeders),101))
        except TypeError:raise ValueError("Invalid seed inventory") from None
        if not 1<=len(entries)<=100 or any(not isinstance(s,Seeder) for s in entries):
            raise ValueError("Invalid seed inventory")
        rows={s.name:s for s in entries}
        if len(rows)!=len(entries):
            raise ValueError("Duplicate seeder")
        self.seeders=MappingProxyType(rows)
        self.order()

    def order(self,names=None):
        if names is None:
            names=tuple(self.seeders)
        if (not isinstance(names,(list,tuple)) or not 1<=len(names)<=100
                or any(not isinstance(n,str) or n not in self.seeders for n in names)
                or len(set(names))!=len(names)):
            raise ValueError("Invalid seed selection")
        done=set()
        active=set()
        ordered=[]
        def visit(name):
            if name in done:return
            if name in active or name not in self.seeders:
                raise ValueError("Cyclic or missing seed dependency")
            active.add(name)
            for prerequisite in self.seeders[name].requires:
                visit(prerequisite)
            active.remove(name)
            done.add(name)
            ordered.append(name)
        for name in names:visit(name)
        return tuple(ordered)

    def _admit(self,db,actor,authorize,names,seed,max_records):
        if not isinstance(db,Database) or not _sync_callback(authorize) or actor is None:
            raise PermissionError("Explicit seed authorization required")
        if type(seed) is not int or not 0<=seed<2**63:
            raise ValueError("Invalid seed execution policy")
        if type(max_records) is not int or not 1<=max_records<=1000000:
            raise ValueError("Invalid reported record limit")
        callbacks=tuple((name,self.seeders[name].run) for name in self.order(names))
        for name,_ in callbacks:
            if sync_call(authorize,actor,name) is not True:
                raise PermissionError("Seed operation denied")
        return callbacks

    def _execute(self,session,callbacks,seed,max_records):
        counts={};total=0
        root=session.get_transaction()
        if root is None or not root.is_active:raise RuntimeError("Seed transaction required")
        for name,callback in callbacks:
            rng=Random(int.from_bytes(sha256(f"{seed}:{name}".encode()).digest(),"big"))
            count=sync_call(callback,session,rng)
            if session.get_transaction() is not root or not root.is_active:
                raise RuntimeError("Seeder ended its transaction")
            if type(count) is not int or count<0 or count>max_records-total:
                raise ValueError("Invalid or excessive reported seed count")
            session.flush();counts[name]=count;total+=count
        return {"counts":counts,"total":total}

    def run(self,db,*,actor,authorize,names=None,seed=0,dry_run=False,max_records=100000):
        if type(dry_run) is not bool:raise ValueError("Invalid seed execution policy")
        callbacks=self._admit(db,actor,authorize,names,seed,max_records)
        order=tuple(name for name,_ in callbacks)
        if dry_run:return {"order":order,"dry_run":True,"counts":{},"total":0}
        with db.transaction() as session:
            result=self._execute(session,callbacks,seed,max_records)
        return {"order":order,"dry_run":False,**result}

    def simulate(self,db,*,actor,authorize,names=None,seed=0,max_records=100000):
        """Run trusted transactional seeders and flush constraints, then roll back.

        Unlike dry_run, this executes callbacks. External side effects and
        database sequences need not roll back; use only disposable databases
        and callbacks that do not commit or perform external effects.
        """
        callbacks=self._admit(db,actor,authorize,names,seed,max_records)
        try:
            with db.transaction() as session:
                result=self._execute(session,callbacks,seed,max_records)
                raise _SimulationRollback()
        except _SimulationRollback:
            pass
        return {"order":tuple(name for name,_ in callbacks),"simulated":True,"committed":False,**result}
