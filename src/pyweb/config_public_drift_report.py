"""Compare explicit public Settings fields without inspecting the database URL."""
from dataclasses import dataclass
from .config import Settings

PUBLIC_FIELDS=("name","environment","debug","cors_origins")

@dataclass(frozen=True)
class ConfigDrift:
    changed: tuple
    unchanged: tuple
    critical: tuple

    @property
    def ready(self):
        return not self.critical

def public_drift(expected,actual,*,fields=PUBLIC_FIELDS,critical=("environment","debug")):
    if not isinstance(expected,Settings) or not isinstance(actual,Settings):
        raise TypeError("Expected Settings")
    if not isinstance(fields,(tuple,list)) or not isinstance(critical,(tuple,list)):
        raise TypeError("Expected field sequences")
    if len(fields)>len(PUBLIC_FIELDS) or len(critical)>len(PUBLIC_FIELDS) or len(set(fields))!=len(fields) or not set(fields)<=set(PUBLIC_FIELDS) or not set(critical)<=set(fields):
        raise ValueError("Invalid public field policy")
    changed=[]
    unchanged=[]
    for field in fields:
        left,right=getattr(expected,field),getattr(actual,field)
        if field=="cors_origins":
            left,right=frozenset(left),frozenset(right)
        (changed if left!=right else unchanged).append(field)
    return ConfigDrift(tuple(changed),tuple(unchanged),tuple(f for f in changed if f in critical))
