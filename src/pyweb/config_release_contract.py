"""Resolved configuration release contracts with metadata-only drift reports."""
from collections.abc import Mapping
from itertools import islice
from types import MappingProxyType
import hashlib
import hmac
import json
import re
from .config_reference_resolution import resolve_config,_TOKEN
from .config_layer_provenance import resolve_layers

class ConfigRelease:
    """Immutable, application-owned configuration snapshot.

    Secret classification is explicit and transitive through references.
    Only explicitly approved public keys are exportable. Reports expose key
    and layer names and change metadata, not raw values. Treat those names
    as trusted administrative metadata, never embed secrets in them.
    """
    def __init__(self,layers,*,secret_keys=(),public_keys=(),required_sources=None):
        rows=tuple(islice(layers,33))
        if not 1<=len(rows)<=32:raise ValueError("Invalid release layers")
        checked=[]
        for name,values in rows:
            if not isinstance(name,str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,80}",name) or not isinstance(values,Mapping) or len(values)>512:
                raise ValueError("Invalid release layer")
            checked.append((name,dict(values)))
        raw,sources=resolve_layers(checked)
        resolved=resolve_config(raw,secret_keys=secret_keys,max_keys=512)
        self._resolved=resolved
        self._sources=MappingProxyType(dict(sources))
        self._layers=tuple(n for n,_ in checked)
        dependencies={}
        for key,value in raw.items():
            # The resolver has already validated the syntax. Match $$ as
            # one escape token, never interpret its second dollar as a ref.
            dependencies[key]=tuple(dict.fromkeys(m.group(1) for m in _TOKEN.finditer(value) if m.group(1) is not None))
        self._dependencies=MappingProxyType(dependencies)
        self._public=self._selection(public_keys)
        if set(self._public)&resolved.secret_keys:raise ValueError("Public configuration depends on secret")
        if required_sources is not None:self.require_sources(required_sources)

    def _selection(self,keys):
        if not isinstance(keys,(tuple,list,set,frozenset)) or len(keys)>512 or any(not isinstance(k,str) or k not in self._sources for k in keys) or len(set(keys))!=len(keys):
            raise ValueError("Invalid configuration selection")
        return tuple(sorted(keys))

    def keys(self):return tuple(sorted(self._sources))

    def dependencies(self,key):
        if key not in self._dependencies:raise KeyError(key)
        return self._dependencies[key]

    def closure(self,keys):
        selected=self._selection(keys)
        found=set();pending=list(selected)
        while pending:
            key=pending.pop()
            if key not in found:
                found.add(key);pending.extend(self.dependencies(key))
        return tuple(sorted(found))

    def affected_by(self,keys):
        changed=set(self._selection(keys))
        return tuple(k for k in self.keys() if changed.intersection(self.closure([k])))

    def catalog(self):
        return {k:{"source":self._sources[k],"dependencies":self.dependencies(k),
                   "secret":k in self._resolved.secret_keys,"public":k in self._public} for k in self.keys()}

    def public_values(self):return {k:self._resolved.values[k] for k in self._public}

    def settings(self):return self._resolved.settings()

    def require_sources(self,policy):
        """Require the winning source of every requested dependency to be trusted."""
        if not isinstance(policy,dict) or len(policy)>512:raise ValueError("Invalid release source policy")
        self._selection(list(policy))
        for key,allowed in policy.items():
            if not isinstance(allowed,(tuple,list,set,frozenset)) or not 1<=len(allowed)<=32 or any(not isinstance(n,str) or n not in self._layers for n in allowed):
                raise ValueError("Invalid allowed sources")
            if any(self._sources[k] not in allowed for k in self.closure([key])):
                raise PermissionError("Untrusted configuration reference source")
        return self

    def fingerprint(self,key):
        """Keyed digest includes private values; never export an unkeyed digest."""
        if type(key) is not bytes or len(key)<32:raise ValueError("Expected release signing key")
        data={"values":dict(self._resolved.values),"catalog":self.catalog(),"layers":self._layers}
        payload=json.dumps(data,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()
        return hmac.new(key,b"pyweb-config-release-v1:"+payload,hashlib.sha256).hexdigest()

    def require_fingerprint(self,key,expected):
        if not isinstance(expected,str) or not re.fullmatch(r"[0-9a-f]{64}",expected) or not hmac.compare_digest(self.fingerprint(key),expected):
            raise ValueError("Configuration release fingerprint mismatch")
        return self

    def diff(self,other,*,critical=()):
        if not isinstance(other,ConfigRelease):raise TypeError("Expected configuration release")
        a,b=set(self.keys()),set(other.keys())
        if not isinstance(critical,(list,tuple,set,frozenset)) or len(critical)>512 or any(not isinstance(k,str) or k not in a|b for k in critical):
            raise ValueError("Invalid critical keys")
        common=a&b
        left,right=self.catalog(),other.catalog()
        changed=tuple(sorted(k for k in common if self._resolved.values[k]!=other._resolved.values[k]))
        metadata=tuple(sorted(k for k in common if left[k]!=right[k]))
        touched=(a^b)|set(changed)|set(metadata)
        # A dependency source change can affect a critical consumer even
        # when its expanded value remains identical.
        impacted=set(self.affected_by(tuple(touched&a)))|set(other.affected_by(tuple(touched&b)))|touched
        critical_changes=tuple(sorted(impacted&set(critical)))
        return {"added":tuple(sorted(b-a)),"removed":tuple(sorted(a-b)),
                "changed":changed,"metadata_changed":metadata,"impacted":tuple(sorted(impacted)),
                "critical":critical_changes,"ready":not critical_changes,"layer_order_changed":self._layers!=other._layers}

    def require_compatible(self,other,*,critical):
        report=self.diff(other,critical=critical)
        if not report["ready"]:raise RuntimeError("Critical configuration release drift")
        return report
