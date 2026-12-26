"""Opt-in namespace-isolated Pennant assignment storage and evaluation.

The legacy assignment table is deliberately not read or modified. Application
migration and explicit authorization are required before using this service.
"""
from sqlalchemy import String, Boolean, select, update, delete
from sqlalchemy.orm import Mapped, mapped_column
from .database import Model
from .pennant import Features
from .persistent_feature_assignments import Assignments
from .pennant_conditional_insert import insert_absent
from .orm_tools import sync_call


class ScopedFeatureAssignment(Model):
    __tablename__ = "pyweb_scoped_feature_assignments"
    namespace: Mapped[str] = mapped_column(String(128), primary_key=True)
    feature: Mapped[str] = mapped_column(String(100), primary_key=True)
    subject: Mapped[str] = mapped_column(String(160), primary_key=True)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False)


class ScopedFeatures:
    """Isolated feature decisions with explicit assignment mutation policy."""

    def __init__(self, db, definitions, *, namespace):
        catalog = Features(db, definitions, namespace=namespace)
        self.db, self.namespace = db, catalog.rollout.namespace
        self.definitions, self.rollout = catalog.definitions, catalog.rollout

    def _names(self, names):
        if names is None:
            return tuple(self.definitions)
        if (not isinstance(names, (tuple, list)) or len(names) > 100
                or any(not isinstance(n, str) or n not in self.definitions for n in names)
                or len(set(names)) != len(names)):
            raise ValueError("Invalid feature selection")
        return tuple(names)

    def _policy(self, actor, authorize, action, feature, subject, enabled):
        self._names([feature])
        Assignments.validate(feature, subject)
        if actor is None or not callable(authorize) or sync_call(
                authorize, actor, self.namespace, action, feature, subject, enabled) is not True:
            raise PermissionError("Assignment access denied")

    def _where(self, feature, subject):
        t = ScopedFeatureAssignment
        return (t.namespace == self.namespace, t.feature == feature, t.subject == subject)

    def decisions(self, subject, principal, *, names=None):
        names = self._names(names)
        Assignments.validate("validation", subject)
        if not names:
            return {}
        t = ScopedFeatureAssignment
        with self.db.transaction() as session:
            values = dict(session.execute(select(t.feature, t.enabled).where(
                t.namespace == self.namespace, t.subject == subject, t.feature.in_(names))).all())
        result = {}
        for name in names:
            definition = self.definitions[name]
            if sync_call(definition.eligible, principal) is not True:
                result[name] = {"enabled": False, "reason": "ineligible"}
            elif name in values:
                result[name] = {"enabled": values[name], "reason": "assignment"}
            else:
                result[name] = {"enabled": self.rollout.bucket(name, subject) < definition.basis_points,
                                "reason": "rollout"}
        return result

    def active(self, feature, subject, principal):
        return self.decisions(subject, principal, names=[feature])[feature]["enabled"]

    def snapshot(self, subject, principal, *, names=None):
        return {name: row["enabled"] for name, row in self.decisions(subject, principal, names=names).items()}

    def inspect(self, feature, subject, *, actor, authorize):
        self._policy(actor, authorize, "read", feature, subject, None)
        with self.db.transaction() as session:
            row = session.get(ScopedFeatureAssignment, (self.namespace, feature, subject))
            return None if row is None else row.enabled

    def compare(self, feature, subject, *, expected, replacement, actor, authorize):
        """Atomically insert, change or remove a known assignment state."""
        if (expected is not None and type(expected) is not bool
                or replacement is not None and type(replacement) is not bool
                or expected is None and replacement is None):
            raise ValueError("Invalid assignment transition")
        self._policy(actor, authorize, "change", feature, subject, replacement)
        t = ScopedFeatureAssignment
        with self.db.transaction() as session:
            if expected is None:
                return insert_absent(session, t, {"namespace": self.namespace,
                    "feature": feature, "subject": subject, "enabled": replacement})
            conditions = (*self._where(feature, subject), t.enabled == expected)
            stmt = delete(t).where(*conditions) if replacement is None else update(t).where(*conditions).values(enabled=replacement)
            return session.execute(stmt).rowcount == 1

    def inventory(self, subject, *, actor, authorize, names=None):
        names = self._names(names)
        Assignments.validate("validation", subject)
        for name in names:
            self._policy(actor, authorize, "read", name, subject, None)
        t = ScopedFeatureAssignment
        with self.db.transaction() as session:
            rows = dict(session.execute(select(t.feature, t.enabled).where(
                t.namespace == self.namespace, t.subject == subject, t.feature.in_(names))).all())
        return {name: rows.get(name) for name in names}

    def reset(self, subject, *, names, actor, authorize):
        names = self._names(names)
        if not names:
            raise ValueError("Empty reset selection")
        for name in names:
            self._policy(actor, authorize, "change", name, subject, None)
        t = ScopedFeatureAssignment
        with self.db.transaction() as session:
            return session.execute(delete(t).where(t.namespace == self.namespace,
                t.subject == subject, t.feature.in_(names))).rowcount

    def with_namespace(self, namespace):
        return ScopedFeatures(self.db, self.definitions, namespace=namespace)

    def compare_many(self, changes, *, actor, authorize):
        """All-or-nothing CAS across a bounded set of namespace assignments.

        False means no change was committed. All authorization completes
        before starting the transaction. Expected values are state, not revisions.
        """
        if not isinstance(changes,(tuple,list)) or not 1<=len(changes)<=100:
            raise ValueError("Invalid assignment batch")
        rows=[];seen=set()
        for row in changes:
            if not isinstance(row,dict) or set(row)!={"feature","subject","expected","replacement"}:
                raise ValueError("Invalid assignment change")
            feature,subject,expected,replacement=(row[k] for k in ("feature","subject","expected","replacement"))
            self._names([feature])
            Assignments.validate(feature,subject)
            if (expected is not None and type(expected) is not bool
                    or replacement is not None and type(replacement) is not bool
                    or expected is None and replacement is None):
                raise ValueError("Invalid assignment transition")
            key=(feature,subject)
            if key in seen:raise ValueError("Duplicate assignment change")
            seen.add(key);rows.append((feature,subject,expected,replacement))
        for feature,subject,_,replacement in rows:
            self._policy(actor,authorize,"change",feature,subject,replacement)
        # Stable order reduces deadlock risk across concurrent batches.
        rows.sort(key=lambda row:row[:2])
        t=ScopedFeatureAssignment
        class Conflict(Exception):pass
        try:
            with self.db.transaction() as session:
                for feature,subject,expected,replacement in rows:
                    if expected is None:
                        ok=insert_absent(session,t,{"namespace":self.namespace,"feature":feature,
                            "subject":subject,"enabled":replacement})
                    else:
                        conditions=(*self._where(feature,subject),t.enabled==expected)
                        statement=(delete(t).where(*conditions) if replacement is None else
                                   update(t).where(*conditions).values(enabled=replacement))
                        ok=session.execute(statement).rowcount==1
                    if not ok:raise Conflict()
        except Conflict:
            return False
        return True

    def _matrix(self,subjects,names):
        names=self._names(names)
        if not isinstance(subjects,(tuple,list)) or not 1<=len(subjects)<=500 or len(subjects)*len(names)>5000:
            raise ValueError("Invalid subject matrix")
        for subject in subjects:Assignments.validate("validation",subject)
        if len(set(subjects))!=len(subjects):raise ValueError("Duplicate subject")
        return tuple(subjects),names

    def _matrix_assignments(self,subjects,names):
        if not names:return {}
        t=ScopedFeatureAssignment
        with self.db.transaction() as session:
            return {(s,f):v for s,f,v in session.execute(select(t.subject,t.feature,t.enabled).where(
                t.namespace==self.namespace,t.subject.in_(subjects),t.feature.in_(names))).all()}

    def subject_inventory(self,subjects,*,names=None,actor,authorize):
        """Read explicit assignments only, with complete authorization preflight."""
        subjects,names=self._matrix(subjects,names)
        if actor is None or not callable(authorize):raise PermissionError("Assignment access denied")
        for subject in subjects:
            for name in names:self._policy(actor,authorize,"read",name,subject,None)
        rows=self._matrix_assignments(subjects,names)
        return {s:{n:rows.get((s,n)) for n in names} for s in subjects}

    def subject_decisions(self,subjects,*,names=None):
        """Evaluate trusted subject/principal pairs against one assignment snapshot."""
        if not isinstance(subjects,(tuple,list)) or not 1<=len(subjects)<=500 or any(not isinstance(v,(tuple,list)) or len(v)!=2 for v in subjects):
            raise ValueError("Expected subject/principal pairs")
        keys,names=self._matrix([v[0] for v in subjects],names)
        principals=dict(subjects)
        stored=self._matrix_assignments(keys,names)
        result={}
        for subject in keys:
            decisions={}
            for name in names:
                definition=self.definitions[name]
                if sync_call(definition.eligible,principals[subject]) is not True:
                    decisions[name]={"enabled":False,"reason":"ineligible"}
                elif (subject,name) in stored:
                    decisions[name]={"enabled":stored[subject,name],"reason":"assignment"}
                else:
                    decisions[name]={"enabled":self.rollout.bucket(name,subject)<definition.basis_points,"reason":"rollout"}
            result[subject]=decisions
        return result

    def subject_snapshots(self,subjects,*,names=None):
        return {s:{n:v["enabled"] for n,v in rows.items()} for s,rows in self.subject_decisions(subjects,names=names).items()}

    def assignment_summary(self,subjects,*,names=None,actor,authorize):
        rows=self.subject_inventory(subjects,names=names,actor=actor,authorize=authorize)
        return {n:{"enabled":sum(v[n] is True for v in rows.values()),
                   "disabled":sum(v[n] is False for v in rows.values()),
                   "unassigned":sum(v[n] is None for v in rows.values())}
                for n in next(iter(rows.values()),{})}
