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

    def decisions(self, subject, principal, *, names=None):
        selected = self._selection(names)
        required = set(selected)
        for name in reversed(self._order):
            if name in required:
                required.update(self.prerequisites[name])
        base = self.features.decisions(subject, principal, names=[
            n for n in self._order if n in required
        ])
        result = {}
        for name in self._order:
            if name not in required:
                continue
            decision = base[name]
            blocked = tuple(p for p in self.prerequisites[name] if not result[p]["enabled"])
            result[name] = {
                "enabled": decision["enabled"] is True and not blocked,
                "reason": "prerequisite" if blocked else decision["reason"],
                "base_reason": decision["reason"],
                "blocked_by": blocked,
            }
        return {name: result[name] for name in selected}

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
