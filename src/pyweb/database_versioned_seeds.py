"""Versioned seed execution with a migration-owned completion ledger.

The application must install SeedCompletion, use a stable release version,
and ensure callbacks only make transactional writes on the provided session.
SQLite, PostgreSQL, MySQL and MariaDB are supported. External side effects are not protected.
"""
from dataclasses import dataclass
from hashlib import sha256
from random import Random
from sqlalchemy import String,BigInteger,select,update
from sqlalchemy.dialects.mysql import VARCHAR
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Mapped,mapped_column
from .database import Database,Model
from .database_seed_plan import SeedPlan
from .orm_tools import sync_call
import re


def _identity_type():
    # Seed identities are case-sensitive across supported engines.
    return String(80).with_variant(VARCHAR(80,charset="utf8mb4",collation="utf8mb4_bin"),"mysql","mariadb")


class SeedCompletion(Model):
    __tablename__="pyweb_seed_completions"
    namespace:Mapped[str]=mapped_column(_identity_type(),primary_key=True)
    release:Mapped[str]=mapped_column(_identity_type(),primary_key=True)
    name:Mapped[str]=mapped_column(_identity_type(),primary_key=True)
    seed:Mapped[int]=mapped_column(BigInteger,nullable=False)
    records:Mapped[int]=mapped_column(BigInteger,nullable=False)


def _label(value):
    if not isinstance(value,str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}",value):
        raise ValueError("Invalid seed ledger identity")
    return value


@dataclass(frozen=True)
class SeedReceipt:
    name:str
    executed:bool
    records:int


class VersionedSeeds:
    def __init__(self,db,plan,*,namespace,release):
        if not isinstance(db,Database) or not isinstance(plan,SeedPlan):
            raise TypeError("Expected database and seed plan")
        if db.engine.dialect.name not in ("sqlite","postgresql","mysql","mariadb"):
            raise ValueError("Unsupported seed ledger database")
        self.db,self.plan=db,plan
        self.namespace,self.release=_label(namespace),_label(release)

    def _admit(self,names,actor,authorize):
        order=self.plan.order(names)
        if actor is None or not callable(authorize):
            raise PermissionError("Seed policy required")
        callbacks=tuple((name,self.plan.seeders[name].run) for name in order)
        for name,_ in callbacks:
            if sync_call(authorize,actor,self.namespace,self.release,name) is not True:
                raise PermissionError("Seed operation denied")
        return callbacks

    def inventory(self,*,actor,authorize,names=None):
        callbacks=self._admit(names,actor,authorize)
        keys=tuple(name for name,_ in callbacks)
        with self.db.transaction() as s:
            rows=s.execute(select(SeedCompletion.name,SeedCompletion.seed,SeedCompletion.records).where(
                SeedCompletion.namespace==self.namespace,SeedCompletion.release==self.release,
                SeedCompletion.name.in_(keys)))
            try:found={n:{"seed":seed,"records":count} for n,seed,count in rows}
            finally:rows.close()
        return {name:found.get(name) for name in keys}

    def run(self,*,actor,authorize,names=None,seed=0,max_records=100000):
        if type(seed) is not int or not 0<=seed<2**63 or type(max_records) is not int or not 1<=max_records<=1000000:
            raise ValueError("Invalid seed execution budget")
        callbacks=self._admit(names,actor,authorize)
        return self._execute(callbacks,seed,max_records)

    def _claim(self,session,table,key,seed):
        dialect=self.db.engine.dialect.name
        values=dict(key,seed=seed,records=0)
        if dialect in ("mysql","mariadb"):
            # Do not use INSERT IGNORE: it can silently suppress non-duplicate errors.
            from .orm_tools import savepoint
            try:
                with savepoint(session):
                    result=session.execute(table.insert().values(**values))
                    result.close()
                return True
            except IntegrityError as exc:
                if exc.connection_invalidated or not exc.orig.args or exc.orig.args[0]!=1062:
                    raise
                return False
        if dialect=="sqlite":
            from sqlalchemy.dialects.sqlite import insert
        else:
            from sqlalchemy.dialects.postgresql import insert
        result=session.execute(insert(table).values(**values).on_conflict_do_nothing(
            index_elements=[table.c.namespace,table.c.release,table.c.name]))
        try:return result.rowcount==1
        finally:result.close()

    def _execute(self,callbacks,seed,max_records,expected=None):
        table=SeedCompletion.__table__
        receipts=[];total=0
        with self.db.transaction() as s:
            root=s.get_transaction()
            for name,callback in callbacks:
                key={"namespace":self.namespace,"release":self.release,"name":name}
                criteria=tuple(table.c[k]==v for k,v in key.items())
                if not self._claim(s,table,key,seed):
                    statement=select(table.c.seed,table.c.records).where(*criteria)
                    if self.db.engine.dialect.name in ("mysql","mariadb"):
                        statement=statement.with_for_update()
                    result=s.execute(statement)
                    try:prior=result.one()
                    finally:result.close()
                    if type(prior.records) is not int or not 0<=prior.records<=1000000:raise ValueError("Invalid seed completion record")
                    if expected is not None and expected[name]!={"seed":prior.seed,"records":prior.records}:
                        raise RuntimeError("Seed review changed")
                    if prior.seed!=seed:raise ValueError("Seed release already used with another seed")
                    receipts.append(SeedReceipt(name,False,prior.records))
                    continue
                if expected is not None and expected[name] is not None:
                    raise RuntimeError("Seed review changed")
                rng=Random(int.from_bytes(sha256(f"{seed}:{name}".encode()).digest(),"big"))
                count=sync_call(callback,s,rng)
                if s.get_transaction() is not root or not root.is_active:
                    raise RuntimeError("Seeder ended its transaction")
                if type(count) is not int or not 0<=count<=max_records-total:
                    raise ValueError("Invalid or excessive reported seed count")
                s.flush()
                result=s.execute(update(table).where(*criteria,table.c.seed==seed,table.c.records==0).values(records=count))
                if result.rowcount!=1:raise RuntimeError("Seed claim changed")
                total+=count
                receipts.append(SeedReceipt(name,True,count))
        return {"receipts":tuple(receipts),"executed":sum(r.executed for r in receipts),
                "skipped":sum(not r.executed for r in receipts),"total":total}


    @staticmethod
    def _review_digest(document):
        import json
        return sha256(json.dumps(document,sort_keys=True,separators=(",",":")).encode()).hexdigest()

    def review(self,*,actor,authorize,names=None,seed=0,max_records=100000):
        if type(seed) is not int or not 0<=seed<2**63 or type(max_records) is not int or not 1<=max_records<=1000000:
            raise ValueError("Invalid seed execution budget")
        inventory=self.inventory(actor=actor,authorize=authorize,names=names)
        if any(v is not None and v["seed"]!=seed for v in inventory.values()):
            raise ValueError("Seed release already used with another seed")
        document={"namespace":self.namespace,"release":self.release,"names":list(inventory),
                  "seed":seed,"max_records":max_records,"expected":inventory}
        return {**document,"digest":self._review_digest(document)}

    def apply_review(self,review,*,actor,authorize,confirmed=False):
        """Bind reviewed ledger state and budget to a single execution transaction.

        The caller must keep seeder implementations stable within a release.
        A digest is an integrity comparison, not an authorization credential.
        """
        from hmac import compare_digest
        if confirmed is not True:raise PermissionError("Seed confirmation required")
        if not isinstance(review,dict) or set(review)!={"namespace","release","names","seed","max_records","expected","digest"}:
            raise ValueError("Invalid seed review")
        names=review["names"];seed=review["seed"];maximum=review["max_records"];expected=review["expected"]
        if (review["namespace"]!=self.namespace or review["release"]!=self.release
                or type(seed) is not int or not 0<=seed<2**63
                or type(maximum) is not int or not 1<=maximum<=1000000):
            raise ValueError("Invalid seed review")
        if not isinstance(names,list) or not 1<=len(names)<=100 or not isinstance(expected,dict) or len(expected)>100:raise ValueError("Invalid seed review inventory")
        order=list(self.plan.order(tuple(names)))
        if names!=order or set(expected)!=set(order):
            raise ValueError("Invalid seed review inventory")
        normalized={}
        for name in order:
            row=expected[name]
            if row is None:normalized[name]=None;continue
            if (not isinstance(row,dict) or set(row)!={"seed","records"} or type(row["seed"]) is not int
                    or row["seed"]!=seed or type(row["records"]) is not int or not 0<=row["records"]<=1000000):
                raise ValueError("Invalid seed completion state")
            normalized[name]=dict(row)
        document={"namespace":self.namespace,"release":self.release,"names":order,
                  "seed":seed,"max_records":maximum,"expected":normalized}
        digest=review["digest"]
        if not isinstance(digest,str) or not re.fullmatch(r"[a-f0-9]{64}",digest) or not compare_digest(digest,self._review_digest(document)):
            raise ValueError("Seed review mismatch")
        callbacks=self._admit(tuple(order),actor,authorize)
        return self._execute(callbacks,seed,maximum,expected=normalized)
