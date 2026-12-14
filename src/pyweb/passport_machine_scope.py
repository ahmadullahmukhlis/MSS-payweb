"""Combine existing machine-token scope validation with trusted client allowlists."""
import re
from fastapi import Depends,HTTPException
from .passport_machine import MachineCredentials
from .oauth import SAFE

def require_machine_clients(credentials,clients,*scopes):
    if not isinstance(credentials,MachineCredentials):
        raise TypeError("Machine credentials service required")
    if not isinstance(clients,(tuple,list,frozenset)) or not 1<=len(clients)<=100:
        raise ValueError("Explicit client allowlist required")
    if any(not isinstance(c,str) or c not in credentials.clients for c in clients) or len(set(clients))!=len(clients):
        raise ValueError("Unknown or duplicate client")
    if not 1<=len(scopes)<=16 or any(not isinstance(s,str) or not re.fullmatch(r"[A-Za-z0-9:._-]{1,64}",s) for s in scopes) or len(set(scopes))!=len(scopes):
        raise ValueError("Invalid required scopes")
    allowed=frozenset(clients)
    validate=credentials.require(*scopes)
    def guard(principal=Depends(validate)):
        if principal["client_id"] not in allowed:
            raise HTTPException(403,"Machine client denied",headers=SAFE)
        return principal
    return guard
