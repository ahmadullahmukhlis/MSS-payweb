"""Calculate a narrower scope set; does not issue tokens or extend expiry."""
from .oauth_scope_policy import ScopePolicy
def delegate_scopes(policy,granted,requested,*,ceiling,required=()):
    if not isinstance(policy,ScopePolicy) or granted is None or requested is None or ceiling is None:
        raise ValueError("Explicit scope sets required")
    parent=policy.request(granted)
    child=policy.request(requested)
    limit=policy.request(ceiling)
    mandatory=policy.request(required)
    if not child or not mandatory<=child or not child<=parent or not child<=limit:
        raise PermissionError("Delegated scope denied")
    return " ".join(sorted(child))

from dataclasses import dataclass

@dataclass(frozen=True)
class DelegationGrant:
    subject: str
    audience: str
    scopes: str
    expires_at: int

def delegation_identity(value):
    if not isinstance(value,str) or not 1<=len(value)<=256 or not value.isprintable() or value.strip()!=value:
        raise ValueError("Invalid identity")
    return value

def delegation_time(value):
    if type(value) is not int or not 0<=value<2**63:
        raise ValueError("Invalid timestamp")
    return value

def delegation_grant(policy,subject,audience,scopes,expires_at):
    if not isinstance(policy,ScopePolicy) or scopes is None:
        raise ValueError("Explicit scopes required")
    granted=policy.scope_string(scopes)
    if not granted:raise ValueError("Empty grant")
    return DelegationGrant(delegation_identity(subject),delegation_identity(audience),granted,delegation_time(expires_at))

def delegation_document(grant):
    if not isinstance(grant,DelegationGrant):raise TypeError("Expected grant")
    return {"subject":grant.subject,"audience":grant.audience,"scopes":grant.scopes,"expires_at":grant.expires_at}

def delegation_load(policy,document):
    if not isinstance(document,dict) or set(document)!={"subject","audience","scopes","expires_at"}:
        raise ValueError("Invalid grant document")
    return delegation_grant(policy,**document)

def delegation_remaining(grant,now):
    return max(0,delegation_time(grant.expires_at)-delegation_time(now))

def delegation_require(policy,grant,*,subject,audience,required,now):
    grant=delegation_load(policy,delegation_document(grant))
    if grant.subject!=delegation_identity(subject) or grant.audience!=delegation_identity(audience) or delegation_remaining(grant,now)==0:
        raise PermissionError("Grant denied")
    policy.require_scopes(grant.scopes,required)
    return grant

def delegation_child(policy,parent,requested,*,audience,ceiling,expires_at,now,required=()):
    parent=delegation_load(policy,delegation_document(parent))
    if parent.audience!=delegation_identity(audience) or not delegation_time(now)<delegation_time(expires_at)<=parent.expires_at:
        raise PermissionError("Delegation lifetime or audience denied")
    scopes=delegate_scopes(policy,parent.scopes,requested,ceiling=ceiling,required=required)
    return delegation_grant(policy,parent.subject,audience,scopes,expires_at)

def delegation_dependency(policy,resolve,*,audience,required,clock):
    from fastapi import Request,HTTPException
    from .orm_tools import sync_call
    audience=delegation_identity(audience);required=policy.request(required)
    if not callable(resolve) or not callable(clock):raise TypeError("Expected callbacks")
    def dependency(request:Request):
        grant=sync_call(resolve,request)
        if grant is None:raise HTTPException(401,"Authentication required",headers={"WWW-Authenticate":"Bearer","Cache-Control":"no-store"})
        try:return delegation_require(policy,grant,subject=grant.subject,audience=audience,required=required,now=sync_call(clock))
        except (AttributeError,TypeError,ValueError,PermissionError):raise HTTPException(403,"Delegation denied",headers={"Cache-Control":"no-store"}) from None
    return dependency

def delegation_guard(policy,handler,*,audience,required,clock):
    from .orm_tools import sync_call
    if not callable(handler) or not callable(clock):raise TypeError("Expected callbacks")
    audience=delegation_identity(audience);required=policy.request(required)
    def invoke(grant,*args,**kwargs):
        delegation_require(policy,grant,subject=grant.subject,audience=audience,required=required,now=sync_call(clock))
        return sync_call(handler,*args,**kwargs)
    return invoke

def delegation_chain(policy,grants,*,now,maximum=8):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=32:raise ValueError("Invalid depth")
    rows=tuple(islice(grants,maximum+1))
    if not rows or len(rows)>maximum:raise ValueError("Invalid lineage")
    result=tuple(delegation_load(policy,delegation_document(g)) for g in rows)
    for grant in result:
        if delegation_remaining(grant,now)==0:raise PermissionError("Expired grant")
    for parent,child in zip(result,result[1:]):
        if parent.subject!=child.subject or parent.audience!=child.audience or child.expires_at>parent.expires_at or not policy.request(child.scopes)<=policy.request(parent.scopes):raise PermissionError("Delegation escalates")
    return result

def delegation_chain_terminal(policy,grants,*,now):
    return delegation_chain(policy,grants,now=now)[-1]

def delegation_chain_report(policy,grants,*,now):
    rows=delegation_chain(policy,grants,now=now)
    return {"depth":len(rows),"subject":rows[-1].subject,"audience":rows[-1].audience,"scopes":rows[-1].scopes,"remaining":delegation_remaining(rows[-1],now)}

def delegation_chain_require(policy,grants,*,now,subject,audience,required):
    terminal=delegation_chain_terminal(policy,grants,now=now)
    return delegation_require(policy,terminal,subject=subject,audience=audience,required=required,now=now)

def delegation_chain_documents(policy,grants,*,now):
    return tuple(delegation_document(g) for g in delegation_chain(policy,grants,now=now))

def delegation_chain_load(policy,documents,*,now):
    from itertools import islice
    rows=tuple(islice(documents,9))
    return delegation_chain(policy,(delegation_load(policy,r) for r in rows),now=now)

def delegation_chain_digest(policy,grants,*,now):
    import hashlib,json
    return hashlib.sha256(json.dumps(delegation_chain_documents(policy,grants,now=now),sort_keys=True,separators=(",",":")).encode()).hexdigest()

def delegation_chain_confirm(policy,grants,expected,*,now):
    import hmac
    rows=delegation_chain(policy,grants,now=now)
    if not isinstance(expected,str) or not expected.isascii() or not hmac.compare_digest(delegation_chain_digest(policy,rows,now=now),expected):raise ValueError("Lineage changed")
    return rows

def delegation_chain_append(policy,grants,requested,*,now,ceiling,expires_at):
    rows=delegation_chain(policy,grants,now=now);parent=rows[-1]
    child=delegation_child(policy,parent,requested,audience=parent.audience,ceiling=ceiling,expires_at=expires_at,now=now)
    return delegation_chain(policy,(*rows,child),now=now)

def delegation_chain_authorized(policy,grants,*,now,actor,authorize):
    from .orm_tools import sync_call
    rows=delegation_chain(policy,grants,now=now)
    if actor is None or not callable(authorize) or sync_call(authorize,actor,rows[-1]) is not True:raise PermissionError("Delegation denied")
    return rows[-1]
