"""Bounded expired machine grant maintenance."""
import time
from sqlalchemy import select,delete
from .passport_machine import MachineCredentials,MachineGrant

def prune_machine_tokens(service,*,limit=500,now=None):
    if not isinstance(service,MachineCredentials):raise TypeError("Machine credentials required")
    if type(limit) is not int or not 1<=limit<=1000:raise ValueError("Invalid batch limit")
    stamp=int(time.time()) if now is None else now
    if type(stamp) is not int or not 0<=stamp<2**63:raise ValueError("Invalid timestamp")
    with service.db.transaction() as s:
        keys=list(s.scalars(select(MachineGrant.digest).where(MachineGrant.expires<=stamp).order_by(MachineGrant.digest).limit(limit+1)))
        if not keys:return {"removed":0,"more":False}
        removed=s.execute(delete(MachineGrant).where(MachineGrant.digest.in_(keys[:limit]),MachineGrant.expires<=stamp)).rowcount
        return {"removed":removed,"more":len(keys)>limit}


def expired_grant_selection(service,clients,*,actor,authorize,limit=500,now=None,dry_run=False):
    """Clean expired grants for explicitly authorized clients, with one global
    deletion budget. Removed client configurations can also be cleaned up.
    """
    import re
    from sqlalchemy import func
    from .orm_tools import sync_call
    if not isinstance(service,MachineCredentials):
        raise TypeError("Machine credentials required")
    if (not isinstance(clients,(tuple,list)) or not 1<=len(clients)<=100
            or any(not isinstance(c,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}",c) for c in clients)
            or len(set(clients))!=len(clients) or type(limit) is not int or not 1<=limit<=1000
            or type(dry_run) is not bool):
        raise ValueError("Invalid retention selection")
    clients=tuple(clients)
    stamp=int(time.time()) if now is None else now
    if type(stamp) is not int or not 0<=stamp<2**63:
        raise ValueError("Invalid timestamp")
    if actor is None or not callable(authorize) or any(
        sync_call(authorize,actor,c,"preview" if dry_run else "prune") is not True for c in clients):
        raise PermissionError("Grant maintenance denied")
    conditions=(MachineGrant.client_id.in_(clients),MachineGrant.expires<=stamp)
    selected=dict.fromkeys(clients,0)
    with service.db.transaction() as s:
        rows=s.execute(select(MachineGrant.digest,MachineGrant.client_id)
            .where(*conditions).order_by(MachineGrant.expires,MachineGrant.digest).limit(limit+1)).all()
        keys=[]
        for key,client in rows[:limit]:
            selected[client]+=1
            keys.append(key)
        removed=0
        if keys and not dry_run:
            removed=s.execute(delete(MachineGrant).where(*conditions,MachineGrant.digest.in_(keys))).rowcount
    return {"selected":selected,"removed":removed,"more":len(rows)>limit,"as_of":stamp}


def prune_client_grant_rounds(service,clients,*,actor,authorize,limit=500,rounds=5,now=None):
    """Run bounded cleanup batches at one fixed expiration cutoff."""
    if type(rounds) is not int or not 1<=rounds<=20:
        raise ValueError("Invalid round limit")
    if not isinstance(clients,(list,tuple)):
        raise ValueError("Invalid client selection")
    clients=tuple(clients)
    stamp=int(time.time()) if now is None else now
    removed=0
    reports=[]
    for _ in range(rounds):
        report=expired_grant_selection(service,clients,actor=actor,authorize=authorize,
                                       limit=limit,now=stamp)
        reports.append(report)
        removed+=report["removed"]
        if not report["more"] or report["removed"]==0:break
    return {"as_of":stamp,"removed":removed,"rounds":tuple(reports),
            "more":reports[-1]["more"]}
