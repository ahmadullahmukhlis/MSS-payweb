"""Opt-in prerequisite-aware evaluation of the existing Pennant catalog."""
from types import MappingProxyType
from fastapi import Depends, HTTPException

from .pennant import Features
from .pennant_guard import FeatureContext
from .persistent_feature_assignments import Assignments


class DependentFeatures:
    def __init__(self, features, prerequisites):
        if not isinstance(features, Features):
            raise TypeError("Expected feature catalog")
        if not isinstance(prerequisites, dict) or len(prerequisites) > 100:
            raise ValueError("Invalid prerequisites")
        known = set(features.definitions)
        graph = {name: () for name in features.definitions}
        for name, parents in prerequisites.items():
            if (name not in known or not isinstance(parents, (tuple, list))
                    or len(parents) > 100 or any(not isinstance(p, str) or p not in known for p in parents)
                    or len(set(parents)) != len(parents)):
                raise ValueError("Invalid prerequisite selection")
            graph[name] = tuple(parents)
        visiting, completed, order = set(), set(), []
        def visit(name):
            if name in visiting:
                raise ValueError("Feature prerequisite cycle")
            if name not in completed:
                visiting.add(name)
                for parent in graph[name]:
                    visit(parent)
                visiting.remove(name)
                completed.add(name)
                order.append(name)
        for name in graph:
            visit(name)
        self.features = features
        self.prerequisites = MappingProxyType(graph)
        self._order = tuple(order)

    def _selection(self, names):
        if names is None:
            return tuple(self.prerequisites)
        if (not isinstance(names, (tuple, list)) or len(names) > 100
                or any(not isinstance(n, str) or n not in self.prerequisites for n in names)
                or len(set(names)) != len(names)):
            raise ValueError("Invalid feature selection")
        return tuple(names)

    def _required(self,selected):
        required=set(selected)
        for name in reversed(self._order):
            if name in required:
                required.update(self.prerequisites[name])
        return tuple(name for name in self._order if name in required)

    def _evaluate(self,base,selected,required):
        result={}
        for name in required:
            decision=base[name]
            blocked=tuple(p for p in self.prerequisites[name] if not result[p]["enabled"])
            result[name]={"enabled":decision["enabled"] is True and not blocked,
                          "reason":"prerequisite" if blocked else decision["reason"],
                          "base_reason":decision["reason"],"blocked_by":blocked}
        return {name:result[name] for name in selected}

    def decisions(self,subject,principal,*,names=None):
        selected=self._selection(names)
        required=self._required(selected)
        base=self.features.decisions(subject,principal,names=required)
        return self._evaluate(base,selected,required)

    def subject_decisions(self,subjects,*,names=None):
        """Resolve transitive dependencies for a bounded subject matrix.

        Base assignment reads share one database query. Eligibility callbacks
        retain the semantics of Features.subject_decisions.
        """
        selected=self._selection(names)
        required=self._required(selected)
        matrix=self.features.subject_decisions(subjects,names=required)
        return {subject:self._evaluate(base,selected,required)
                for subject,base in matrix.items()}

    def subject_snapshots(self,subjects,*,names=None):
        return {subject:{name:row["enabled"] for name,row in values.items()}
                for subject,values in self.subject_decisions(subjects,names=names).items()}

    def authorized_subject_decisions(self,actor,subjects,*,authorize,names=None):
        from itertools import islice
        from .orm_tools import sync_call
        if actor is None or not callable(authorize):
            raise PermissionError("Feature matrix denied")
        if isinstance(subjects,(str,bytes)):
            raise ValueError("Invalid subject selection")
        rows=tuple(islice(subjects,501))
        if len(rows)>500:
            raise ValueError("Subject budget exceeded")
        selected=self._selection(names)
        required=self._required(selected)
        seen=set()
        for row in rows:
            if not isinstance(row,(tuple,list)) or len(row)!=2:
                raise ValueError("Invalid subject entry")
            subject,_=row
            Assignments.validate("validation",subject)
            if subject in seen:
                raise ValueError("Duplicate subject")
            seen.add(subject)
        if len(rows)*len(required)>5000:
            raise ValueError("Feature matrix exceeds budget")
        for subject,principal in rows:
            if sync_call(authorize,actor,subject,principal,required) is not True:
                raise PermissionError("Feature matrix denied")
        return self.subject_decisions(rows,names=selected)

    def snapshot(self, subject, principal, *, names=None):
        return {n: d["enabled"] for n, d in self.decisions(subject, principal, names=names).items()}

    def active(self, name, subject, principal):
        return self.snapshot(subject, principal, names=[name])[name]


def require_dependent_feature(catalog, name, resolve_context):
    if not isinstance(catalog, DependentFeatures) or not callable(resolve_context):
        raise TypeError("Expected dependency catalog and context resolver")
    catalog._selection([name])

    def guard(context: FeatureContext = Depends(resolve_context)):
        if not isinstance(context, FeatureContext) or context.principal is None:
            raise HTTPException(status_code=404, detail="Not found")
        try:
            Assignments.validate(name, context.subject)
        except ValueError:
            raise HTTPException(status_code=404, detail="Not found") from None
        if not catalog.active(name, context.subject, context.principal):
            raise HTTPException(status_code=404, detail="Not found")
        return context
    return guard
