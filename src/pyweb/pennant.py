"""Application feature definitions using persistent assignments and deterministic rollout."""
from dataclasses import dataclass
from types import MappingProxyType
from .feature_rollout import FeatureRollout
from .persistent_feature_assignments import FeatureAssignment,Assignments
from sqlalchemy import select

@dataclass(frozen=True)
class Feature:
    basis_points:int=0
    eligible:object=lambda principal:True
    def __post_init__(self):
        if type(self.basis_points) is not int or not 0<=self.basis_points<=10000 or not callable(self.eligible):
            raise ValueError("Invalid feature definition")

class Features:
    def __init__(self,db,definitions,*,namespace="default"):
        from collections.abc import Mapping
        if not isinstance(definitions,Mapping):
            raise TypeError("Expected a mapping of feature names to definitions")
        self.db=db;self.definitions=dict(definitions)
        if not 1<=len(self.definitions)<=100:raise ValueError("Invalid feature catalog")
        for name,feature in self.definitions.items():
            Assignments.validate(name,"validation")
            if not isinstance(feature,Feature):raise TypeError("Expected Feature")
        self.definitions=MappingProxyType(self.definitions)
        self.rollout=FeatureRollout(db,namespace=namespace)

    def defined(self,name):
        """Return whether a feature is registered without evaluating it."""
        if not isinstance(name,str):raise TypeError("Expected feature name")
        return name in self.definitions

    def catalog(self):
        """Return public configuration metadata without invoking eligibility callbacks."""
        return {name:{"basis_points":feature.basis_points} for name,feature in self.definitions.items()}

    def snapshot(self,subject,principal,*,names=None):
        return {name:decision['enabled'] for name,decision in self.decisions(subject,principal,names=names).items()}

    def decisions(self,subject,principal,*,names=None):
        if names is None:names=tuple(self.definitions)
        else:
            if isinstance(names,(str,bytes)):raise ValueError("Invalid feature selection")
            from itertools import islice
            names=tuple(islice(names,101))
        if len(names)>100 or any(not isinstance(name,str) for name in names) or len(set(names))!=len(names) or any(name not in self.definitions for name in names):
            raise ValueError("Invalid feature selection")
        for name in names:Assignments.validate(name,subject)
        if not names:return {}
        with self.db.transaction() as s:
            assignments=dict(s.execute(select(FeatureAssignment.feature,FeatureAssignment.enabled)
                .where(FeatureAssignment.subject==subject,FeatureAssignment.feature.in_(names))).all())
        result={}
        for name in names:
            feature=self.definitions[name]
            from .orm_tools import sync_call
            if sync_call(feature.eligible,principal) is not True:result[name]={"enabled":False,"reason":"ineligible"}
            elif name in assignments:result[name]={"enabled":assignments[name],"reason":"assignment"}
            else:result[name]={"enabled":self.rollout.bucket(name,subject)<feature.basis_points,"reason":"rollout"}
        return result

    def partition(self,subject,principal,*,names=None):
        """Group feature names by decision without repeating eligibility checks."""
        snapshot=self.snapshot(subject,principal,names=names)
        result={"enabled":[],"disabled":[]}
        for name,enabled in snapshot.items():
            result["enabled" if enabled else "disabled"].append(name)
        return result

    def names_by_reason(self,subject,principal,reason,*,names=None):
        """Return selected feature names matching a known decision reason."""
        if reason not in ("ineligible","assignment","rollout"):raise ValueError("Invalid feature decision reason")
        return [name for name,decision in self.decisions(subject,principal,names=names).items() if decision["reason"]==reason]

    def names(self):
        return tuple(self.definitions)

    def rollout_basis_points(self,name):
        return self.definitions[name].basis_points

    def count_by_decision(self,subject,principal,*,names=None):
        result={"enabled":0,"disabled":0}
        for enabled in self.snapshot(subject,principal,names=names).values():
            result["enabled" if enabled else "disabled"]+=1
        return result

    def count_by_reason(self,subject,principal,*,names=None):
        result={"ineligible":0,"assignment":0,"rollout":0}
        for decision in self.decisions(subject,principal,names=names).values():result[decision["reason"]]+=1
        return result

    def require_active(self,name,subject,principal):
        if not self.active(name,subject,principal):raise PermissionError("Feature not active")

    def defined_all(self,names):
        if not isinstance(names,(list,tuple)) or not names or len(names)>100:raise ValueError("Invalid feature selection")
        return all(self.defined(name) for name in names)

    def undefined_names(self,names):
        if not isinstance(names,(list,tuple)) or len(names)>100 or any(not isinstance(name,str) for name in names):raise ValueError("Invalid feature selection")
        return [name for name in names if not self.defined(name)]

    def none_active(self,subject,principal,*,names):
        return not self.any_active(subject,principal,names=names)

    def require_all_active(self,subject,principal,*,names):
        if not self.all_active(subject,principal,names=names):raise PermissionError("Required feature inactive")

    def require_any_active(self,subject,principal,*,names):
        if not self.any_active(subject,principal,names=names):raise PermissionError("Required features inactive")

    def active_names(self,subject,principal,*,names=None):
        """Return enabled feature names in catalog or requested order."""
        return [name for name,enabled in self.snapshot(subject,principal,names=names).items() if enabled]

    def inactive_names(self,subject,principal,*,names=None):
        """Return disabled feature names in catalog or selection order."""
        return [name for name,enabled in self.snapshot(subject,principal,names=names).items() if not enabled]

    def all_active(self,subject,principal,*,names):
        snapshot=self.snapshot(subject,principal,names=names)
        if not snapshot:raise ValueError("Expected at least one feature")
        return all(snapshot.values())

    def any_active(self,subject,principal,*,names):
        snapshot=self.snapshot(subject,principal,names=names)
        if not snapshot:raise ValueError("Expected at least one feature")
        return any(snapshot.values())

    def decision(self,name,subject,principal):
        """Return one feature decision using the same eligibility and override policy."""
        return self.decisions(subject,principal,names=(name,))[name]

    def active(self,name,subject,principal):
        return self.snapshot(subject,principal,names=(name,))[name]

    def decision_summary(self,subject,principal,*,names=None):
        """Count decisions by reason and state in one evaluation pass."""
        result={reason:{"enabled":0,"disabled":0} for reason in ("ineligible","assignment","rollout")}
        for decision in self.decisions(subject,principal,names=names).values():
            result[decision["reason"]]["enabled" if decision["enabled"] else "disabled"]+=1
        return result
