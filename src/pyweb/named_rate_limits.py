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


    def count(self):
        return len(self._policies)

    def require_names(self,names):
        if not isinstance(names,(tuple,list)) or not 1<=len(names)<=64 or any(not isinstance(n,str) for n in names) or len(set(names))!=len(names):
            raise ValueError("Invalid policy selection")
        for name in names:
            self._get(name)
        return tuple(names)

    def register_many(self,policies):
        if not isinstance(policies,dict) or not 1<=len(policies)<=256 or len(self._policies)+len(policies)>256:
            raise ValueError("Invalid policy batch")
        for name,spec in policies.items():
            validate_namespace(name)
            if name in self._policies or not isinstance(spec,(tuple,list)) or len(spec)!=2 or not callable(getattr(spec[0],"allow",None)) or not callable(spec[1]):
                raise ValueError("Invalid policy")
        self._policies.update({n:tuple(spec) for n,spec in policies.items()})
        return self

    def replace(self,name,limiter,identity):
        self._get(name)
        if not callable(getattr(limiter,"allow",None)) or not callable(identity):
            raise TypeError("Invalid policy")
        self._policies[name]=(limiter,identity)
        return self

    def forget_many(self,names):
        names=self.require_names(names)
        return tuple(n for n in names if self.forget(n))

    def clear(self):
        count=len(self._policies)
        self._policies.clear()
        return count

    def missing(self,names):
        if not isinstance(names,(tuple,list)) or len(names)>256:
            raise ValueError("Invalid policy selection")
        for name in names:
            validate_namespace(name)
        return tuple(dict.fromkeys(n for n in names if not self.has(n)))

    def keys_for(self,names,identity):
        return {n:self.key(n,identity) for n in self.require_names(names)}

    def decisions(self,identities):
        """Consume permits sequentially; decisions are not atomic."""
        if not isinstance(identities,dict):
            raise ValueError("Invalid identities")
        names=self.require_names(list(identities))
        for name in names:
            self.key(name,identities[name])
        return {n:self.decision(n,identities[n]) for n in names}

    def clone(self):
        result=NamedRateLimits()
        result._policies=dict(self._policies)
        return result
