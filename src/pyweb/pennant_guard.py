"""Server-side feature gating for authenticated FastAPI routes."""
from dataclasses import dataclass
from fastapi import Depends, HTTPException
from .pennant import Features
from .persistent_feature_assignments import Assignments


@dataclass(frozen=True)
class FeatureContext:
    subject: str
    principal: object


def require_feature(features: Features, name: str, resolve_context):
    """Return a dependency using a trusted, application-provided identity resolver.

    The resolver must authenticate the caller and derive the subject from server
    state. Feature eligibility does not replace resource authorization.
    """
    if not isinstance(features, Features) or not callable(resolve_context):
        raise TypeError("Feature catalog and context resolver required")
    if not isinstance(name, str) or name not in features.definitions:
        raise ValueError("Unknown feature")

    def guard(context: FeatureContext = Depends(resolve_context)) -> FeatureContext:
        if not isinstance(context, FeatureContext) or context.principal is None:
            raise HTTPException(status_code=404, detail="Not found")
        try:
            Assignments.validate(name, context.subject)
        except ValueError:
            raise HTTPException(status_code=404, detail="Not found") from None
        if not features.active(name, context.subject, context.principal):
            raise HTTPException(status_code=404, detail="Not found")
        return context

    return guard
