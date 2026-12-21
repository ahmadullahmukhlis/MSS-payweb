"""Application-owned named rate limiting policies."""
from .distributed_rate_limit_route_contract import (
    validate_namespace, scoped_key, rate_decision,
    strict_limit_dependency, multi_limit_dependency,
)


class NamedRateLimits:
    def __init__(self):
        self._policies = {}

    def register(self, name, limiter, identity):
        validate_namespace(name)
        if name in self._policies:
            raise ValueError("Duplicate rate limit policy")
        if len(self._policies) >= 256:
            raise ValueError("Rate limit policy capacity exceeded")
        if not callable(getattr(limiter, "allow", None)) or not callable(identity):
            raise TypeError("Expected limiter and identity resolver")
        self._policies[name] = (limiter, identity)
        return self

    def register_if_missing(self, name, limiter, identity):
        validate_namespace(name)
        if self.has(name):
            return False
        self.register(name, limiter, identity)
        return True

    def has(self, name):
        return name in self._policies

    def names(self):
        return tuple(self._policies)

    def forget(self, name):
        return self._policies.pop(name, None) is not None

    def catalog(self):
        return tuple({"name": name} for name in self.names())

    def _get(self, name):
        if name not in self._policies:
            raise KeyError(name)
        return self._policies[name]

    def key(self, name, identity):
        self._get(name)
        return scoped_key(name, identity)

    def decision(self, name, identity):
        limiter, _ = self._get(name)
        return rate_decision(limiter, name, identity)

    def dependency(self, name):
        limiter, identity = self._get(name)
        return strict_limit_dependency(limiter, identity, namespace=name)

    def dependencies(self, names):
        """Sequential checks: a preceding permit is consumed even if a later policy denies."""
        from itertools import islice
        if isinstance(names, (str, bytes)):
            raise TypeError("Expected policy names")
        names = tuple(islice(names, 65))
        if not names or len(names) > 64 or len(set(names)) != len(names):
            raise ValueError("Expected 1 to 64 unique policy names")
        policies = []
        for name in names:
            limiter, identity = self._get(name)
            policies.append((limiter, identity, name))
        return multi_limit_dependency(policies)
