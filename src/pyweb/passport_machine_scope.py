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

def machine_scope_set(scopes):
    if not isinstance(scopes,(tuple,list,frozenset)) or not 1<=len(scopes)<=16 or any(not isinstance(s,str) or not re.fullmatch(r'[A-Za-z0-9:._-]{1,64}',s) for s in scopes) or len(set(scopes))!=len(scopes):raise ValueError('Invalid scopes')
    return frozenset(scopes)

def machine_policy_matrix(credentials,policies):
    if not isinstance(credentials,MachineCredentials) or not isinstance(policies,dict) or not 1<=len(policies)<=100:raise ValueError('Invalid machine policy')
    result={}
    for client,scopes in policies.items():
        if client not in credentials.clients:raise ValueError('Unknown client')
        wanted=machine_scope_set(scopes)
        if not wanted<=credentials.clients[client].scopes:raise ValueError('Unconfigured client scopes')
        result[client]=wanted
    return result

def machine_common_scopes(credentials,policies):
    rows=machine_policy_matrix(credentials,policies)
    return frozenset.intersection(*rows.values())

def machine_policy_catalog(credentials,policies):
    return {client:tuple(sorted(scopes)) for client,scopes in sorted(machine_policy_matrix(credentials,policies).items())}

def machine_principal_scopes(credentials,principal):
    if not isinstance(credentials,MachineCredentials) or not isinstance(principal,dict) or not isinstance(principal.get('client_id'),str) or principal['client_id'] not in credentials.clients:raise ValueError('Invalid machine principal')
    scopes=machine_scope_set(principal.get('scopes'))
    return scopes & credentials.clients[principal['client_id']].scopes

def machine_policy_decision(credentials,principal,policies):
    matrix=machine_policy_matrix(credentials,policies);granted=machine_principal_scopes(credentials,principal);wanted=matrix.get(principal['client_id'])
    return wanted is not None and wanted<=granted

def require_machine_policy_principal(credentials,principal,policies):
    try:allowed=machine_policy_decision(credentials,principal,policies)
    except ValueError:allowed=False
    if not allowed:raise HTTPException(403,'Machine client denied',headers=SAFE)
    return principal

def require_machine_policy(credentials,policies,*,base_scopes):
    matrix=machine_policy_matrix(credentials,policies);base=machine_scope_set(base_scopes)
    if any(not base<=wanted for wanted in matrix.values()):raise ValueError('Base scopes must be required for every client')
    validate=credentials.require(*sorted(base))
    def guard(principal=Depends(validate)):
        return require_machine_policy_principal(credentials,principal,matrix)
    return guard

def machine_policy_changes(credentials,before,after):
    a,b=map(lambda p:machine_policy_matrix(credentials,p),(before,after))
    return {'added':tuple(sorted(b.keys()-a.keys())),'removed':tuple(sorted(a.keys()-b.keys())),'changed':tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}

def restrict_machine_policy(credentials,policies,clients):
    matrix=machine_policy_matrix(credentials,policies)
    if not isinstance(clients,(list,tuple)) or not clients or any(not isinstance(c,str) or c not in matrix for c in clients) or len(set(clients))!=len(clients):raise ValueError('Invalid client selection')
    return {c:matrix[c] for c in clients}


def require_machine_policy_tightening(credentials,before,after):
    """Permit client removal or additional required scopes, not expanded access."""
    old=machine_policy_matrix(credentials,before)
    new=machine_policy_matrix(credentials,after)
    if not new.keys()<=old.keys() or any(not old[key]<=scopes for key,scopes in new.items()):
        raise PermissionError("Machine policy expansion denied")
    return new
