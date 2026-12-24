"""Persistent, expiring variant assignments for opt-in Pennant experiments."""
from dataclasses import dataclass
from sqlalchemy import String,BigInteger,select,update,delete
from sqlalchemy.orm import Mapped,mapped_column
import time
from .database import Model
from .pennant_variants import Experiment,VariantDecision
from .persistent_feature_assignments import Assignments
from .orm_tools import sync_call


class VariantAssignment(Model):
    __tablename__="pyweb_variant_assignments"
    namespace:Mapped[str]=mapped_column(String(128),primary_key=True)
    feature:Mapped[str]=mapped_column(String(100),primary_key=True)
    subject:Mapped[str]=mapped_column(String(160),primary_key=True)
    variant:Mapped[str]=mapped_column(String(64),nullable=False)
    expires:Mapped[int|None]=mapped_column(BigInteger,nullable=True)


@dataclass(frozen=True)
class AssignmentState:
    variant:str
    expires:int|None=None


class PersistentExperiment(Experiment):
    """Stored overrides never bypass the existing eligibility or feature gate.

    Install the VariantAssignment table with an application migration. Stored
    assignment reads are not authorization decisions or secret storage.
    """
    def _identity(self,subject):
        Assignments.validate(self.name,subject)
        return (self.rollout.namespace,self.name,subject)

    def _state(self,state):
        if state is not None and (not isinstance(state,AssignmentState)
                or not isinstance(state.variant,str) or state.variant not in self.weights
                or state.expires is not None and (type(state.expires) is not int or not 0<=state.expires<2**63)):
            raise ValueError("Invalid variant assignment")
        return state

    def inspect_assignment(self,subject,*,actor,authorize):
        key=self._identity(subject)
        if actor is None or not callable(authorize) or sync_call(authorize,actor,self.name,subject,"read") is not True:
            raise PermissionError("Assignment access denied")
        with self.features.db.transaction() as session:
            row=session.get(VariantAssignment,key)
            return None if row is None else AssignmentState(row.variant,row.expires)

    def compare_assignment(self,subject,*,expected,replacement,actor,authorize):
        """Atomically create, replace or remove a stored assignment."""
        key=self._identity(subject)
        # Permit stale variant names in an expected state so operators can
        # remove an obsolete assignment after changing experiment weights.
        if expected is not None and (not isinstance(expected,AssignmentState)
                or not isinstance(expected.variant,str) or not 1<=len(expected.variant)<=64
                or expected.expires is not None and (type(expected.expires) is not int or not 0<=expected.expires<2**63)):
            raise ValueError("Invalid expected assignment")
        self._state(replacement)
        if expected is None and replacement is None:
            raise ValueError("No assignment transition")
        if actor is None or not callable(authorize) or sync_call(authorize,actor,self.name,subject,replacement) is not True:
            raise PermissionError("Assignment change denied")
        table=VariantAssignment.__table__
        criteria=(table.c.namespace==key[0],table.c.feature==key[1],table.c.subject==key[2])
        with self.features.db.transaction() as session:
            if expected is None:
                dialect=session.get_bind(mapper=VariantAssignment).dialect.name
                if dialect=="sqlite":
                    from sqlalchemy.dialects.sqlite import insert
                elif dialect=="postgresql":
                    from sqlalchemy.dialects.postgresql import insert
                else:
                    raise ValueError("Unsupported conditional insert database")
                stmt=insert(table).values(namespace=key[0],feature=key[1],subject=key[2],
                      variant=replacement.variant,expires=replacement.expires
                      ).on_conflict_do_nothing(index_elements=[table.c.namespace,table.c.feature,table.c.subject])
                return session.execute(stmt).rowcount==1
            match=(*criteria,table.c.variant==expected.variant,
                   table.c.expires.is_(None) if expected.expires is None else table.c.expires==expected.expires)
            stmt=delete(table).where(*match) if replacement is None else update(table).where(*match).values(
                variant=replacement.variant,expires=replacement.expires)
            return session.execute(stmt).rowcount==1

    def decide(self,subject,principal,*,override=None,authorize_override=None):
        # Explicit temporary overrides retain the original authorization path.
        base=super().decide(subject,principal,override=override,authorize_override=authorize_override)
        if base.reason!="allocation":
            return base
        with self.features.db.transaction() as session:
            row=session.get(VariantAssignment,self._identity(subject))
            if row is None or row.expires is not None and row.expires<=int(time.time()):
                return base
            if row.variant not in self.weights:
                return VariantDecision(self.control,"stale_assignment")
            return VariantDecision(row.variant,"stored_assignment")


    def decisions(self,subjects):
        """Resolve feature gates and stored variants in at most two reads.

        The two reads are independent snapshots, not an authorization cache.
        """
        if not isinstance(subjects,(tuple,list)) or len(subjects)>500:
            raise ValueError("Invalid subject selection")
        rows=[]
        seen=set()
        for row in subjects:
            if not isinstance(row,(tuple,list)) or len(row)!=2:
                raise ValueError("Expected subject and principal")
            subject,principal=row
            self._identity(subject)
            if subject in seen:
                raise ValueError("Duplicate subject")
            seen.add(subject)
            rows.append((subject,principal))
        eligible=[(s,p) for s,p in rows if p is not None and sync_call(self.eligible,p) is True]
        gates=self.features.subject_decisions(eligible,names=[self.name]) if eligible else {}
        active=[s for s in gates if gates[s][self.name]["enabled"] is True]
        stored={}
        if active:
            stamp=int(time.time())
            with self.features.db.transaction() as session:
                stmt=select(VariantAssignment.subject,VariantAssignment.variant).where(
                    VariantAssignment.namespace==self.rollout.namespace,
                    VariantAssignment.feature==self.name,
                    VariantAssignment.subject.in_(active),
                    (VariantAssignment.expires.is_(None)) | (VariantAssignment.expires>stamp))
                stored=dict(session.execute(stmt).all())
        result=[]
        for subject,_ in rows:
            if subject not in gates:
                decision=VariantDecision(self.control,"ineligible")
            elif not gates[subject][self.name]["enabled"]:
                decision=VariantDecision(self.control,"disabled")
            elif subject not in stored:
                decision=VariantDecision(self._choose(subject),"allocation")
            elif stored[subject] not in self.weights:
                decision=VariantDecision(self.control,"stale_assignment")
            else:
                decision=VariantDecision(stored[subject],"stored_assignment")
            result.append(decision)
        return tuple(result)

    def assignment_inventory(self,subjects,*,actor,authorize):
        if not isinstance(subjects,(tuple,list)) or not 1<=len(subjects)<=500:
            raise ValueError("Invalid assignment inventory")
        keys=tuple(subjects)
        for subject in keys:
            self._identity(subject)
        if len(set(keys))!=len(keys):
            raise ValueError("Duplicate subject")
        if actor is None or not callable(authorize) or any(
                sync_call(authorize,actor,self.name,subject,"read") is not True for subject in keys):
            raise PermissionError("Assignment access denied")
        with self.features.db.transaction() as session:
            stmt=select(VariantAssignment.subject,VariantAssignment.variant,VariantAssignment.expires).where(
                VariantAssignment.namespace==self.rollout.namespace,
                VariantAssignment.feature==self.name,VariantAssignment.subject.in_(keys))
            found={s:AssignmentState(v,e) for s,v,e in session.execute(stmt)}
        return {s:found.get(s) for s in keys}


    def compare_assignments(self,changes,*,actor,authorize):
        """Apply a bounded collection of conditional changes in one transaction.

        Missing, stale, or concurrently changed assignments cause the entire
        batch to roll back. Expired assignments remain explicit stored states.
        """
        if not isinstance(changes,(list,tuple)) or not 1<=len(changes)<=100:
            raise ValueError("Invalid assignment batch")
        rows=[]
        seen=set()
        for row in changes:
            if not isinstance(row,(list,tuple)) or len(row)!=3:
                raise ValueError("Invalid assignment transition")
            subject,expected,replacement=row
            key=self._identity(subject)
            if subject in seen or expected is None and replacement is None:
                raise ValueError("Invalid assignment transition")
            seen.add(subject)
            if expected is not None and (not isinstance(expected,AssignmentState)
                    or not isinstance(expected.variant,str) or not 1<=len(expected.variant)<=64
                    or expected.expires is not None and (type(expected.expires) is not int or not 0<=expected.expires<2**63)):
                raise ValueError("Invalid expected assignment")
            self._state(replacement)
            rows.append((key,expected,replacement))
        rows.sort(key=lambda row:row[0])
        if actor is None or not callable(authorize) or any(
                sync_call(authorize,actor,self.name,key[2],replacement) is not True
                for key,_,replacement in rows):
            raise PermissionError("Assignment change denied")
        table=VariantAssignment.__table__
        class Conflict(Exception):
            pass
        try:
            with self.features.db.transaction() as session:
                insert=None
                if any(expected is None for _,expected,_ in rows):
                    dialect=session.get_bind(mapper=VariantAssignment).dialect.name
                    if dialect=="sqlite":
                        from sqlalchemy.dialects.sqlite import insert
                    elif dialect=="postgresql":
                        from sqlalchemy.dialects.postgresql import insert
                    else:
                        raise ValueError("Unsupported conditional insert database")
                for key,expected,replacement in rows:
                    if expected is None:
                        stmt=insert(table).values(namespace=key[0],feature=key[1],subject=key[2],
                            variant=replacement.variant,expires=replacement.expires).on_conflict_do_nothing(
                            index_elements=[table.c.namespace,table.c.feature,table.c.subject])
                    else:
                        match=(table.c.namespace==key[0],table.c.feature==key[1],table.c.subject==key[2],
                               table.c.variant==expected.variant,
                               table.c.expires.is_(None) if expected.expires is None else table.c.expires==expected.expires)
                        stmt=delete(table).where(*match) if replacement is None else update(table).where(*match).values(
                            variant=replacement.variant,expires=replacement.expires)
                    if session.execute(stmt).rowcount!=1:
                        raise Conflict()
            return True
        except Conflict:
            return False
