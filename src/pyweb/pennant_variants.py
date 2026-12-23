"""Deterministic multi-variant experiment selection using Pennant's rollout."""
from dataclasses import dataclass
import re
from types import MappingProxyType

from fastapi import Depends, HTTPException
from .feature_rollout import FeatureRollout
from .pennant import Features
from .pennant_guard import FeatureContext
from .persistent_feature_assignments import Assignments
from .orm_tools import sync_call

_VARIANT = re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,63}")


@dataclass(frozen=True)
class VariantDecision:
    variant: str
    reason: str


class Experiment:
    def __init__(self, features, name, weights, *, control, namespace="experiments",
                 eligible=lambda principal: True):
        if not isinstance(features, Features) or name not in features.definitions:
            raise ValueError("Unknown feature")
        if (not isinstance(weights, dict) or not 2 <= len(weights) <= 20
                or any(not isinstance(n,str) or not _VARIANT.fullmatch(n)
                       or type(w) is not int or not 0 <= w <= 10000 for n,w in weights.items())
                or sum(weights.values()) != 10000 or control not in weights):
            raise ValueError("Invalid experiment weights")
        if not callable(eligible):
            raise TypeError("Expected eligibility callback")
        self.features, self.name, self.control = features, name, control
        self.weights = MappingProxyType(dict(weights))
        self.rollout = FeatureRollout(features.db, namespace=namespace)
        self.eligible = eligible

    def _choose(self, subject):
        bucket = self.rollout.bucket(self.name, subject)
        upper = 0
        for name, weight in self.weights.items():
            upper += weight
            if bucket < upper:
                return name
        raise RuntimeError("Invalid allocation")

    def decide(self, subject, principal, *, override=None, authorize_override=None):
        Assignments.validate(self.name, subject)
        if override is not None:
            if not isinstance(override,str) or override not in self.weights:
                raise ValueError("Unknown variant")
            if (not callable(authorize_override) or principal is None
                    or sync_call(authorize_override, principal, self.name, subject, override) is not True):
                raise PermissionError("Variant override denied")
        if principal is None or sync_call(self.eligible, principal) is not True:
            return VariantDecision(self.control,"ineligible")
        if not self.features.active(self.name, subject, principal):
            return VariantDecision(self.control,"disabled")
        if override is not None:
            return VariantDecision(override,"override")
        return VariantDecision(self._choose(subject),"allocation")

    def decisions(self, subjects):
        if not isinstance(subjects, (tuple,list)) or len(subjects) > 500:
            raise ValueError("Invalid subject selection")
        checked = []
        seen = set()
        for row in subjects:
            if not isinstance(row,(tuple,list)) or len(row) != 2:
                raise ValueError("Expected subject and principal")
            subject, principal = row
            Assignments.validate(self.name, subject)
            if subject in seen:
                raise ValueError("Duplicate subject")
            seen.add(subject)
            checked.append((subject,principal))
        return tuple(self.decide(subject,principal) for subject,principal in checked)

    def allocation(self):
        return dict(self.weights)


def variant_dependency(experiment, resolve_context):
    if not isinstance(experiment, Experiment) or not callable(resolve_context):
        raise TypeError("Expected experiment and identity resolver")
    def dependency(context: FeatureContext = Depends(resolve_context)):
        if not isinstance(context,FeatureContext) or context.principal is None:
            raise HTTPException(status_code=404,detail="Not found")
        try:
            Assignments.validate(experiment.name,context.subject)
        except ValueError:
            raise HTTPException(status_code=404,detail="Not found") from None
        return experiment.decide(context.subject,context.principal).variant
    return dependency
