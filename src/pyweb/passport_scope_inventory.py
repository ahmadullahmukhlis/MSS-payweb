"""Aggregate active grants by effective scope for a single authorized client."""
import time,re
from collections import Counter
from sqlalchemy import select
from .orm_tools import sync_call
from .passport_machine import MachineCredentials,MachineGrant
def scope_inventory(service,actor,client_id,authorize,*,limit=1000,now=None):
    if not isinstance(service,MachineCredentials) or not callable(authorize):raise TypeError("Credentials and policy required")
    if not isinstance(client_id,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}",client_id):raise ValueError("Invalid client")
    if actor is None or sync_call(authorize,actor,client_id) is not True:raise PermissionError("Inventory denied")
    if client_id not in service.clients:raise ValueError("Unknown configured client")
    if type(limit) is not int or not 1<=limit<=5000:raise ValueError("Invalid inventory budget")
    stamp=int(time.time()) if now is None else now
    if type(stamp) is not int or stamp<0:raise ValueError("Invalid time")
    with service.db.transaction() as s:
        rows=list(s.scalars(select(MachineGrant.scopes).where(MachineGrant.client_id==client_id,MachineGrant.expires>stamp).limit(limit+1)))
    if len(rows)>limit:raise ValueError("Inventory budget exceeded")
    counts=Counter()
    for value in rows:
        if not isinstance(value,str):raise ValueError("Invalid grant")
        counts.update(set(value.split())&service.clients[client_id].scopes)
    return {"client_id":client_id,"active_tokens":len(rows),"scopes":{name:counts[name] for name in sorted(service.clients[client_id].scopes)}}

def validate_scope_inventory(row):
    if not isinstance(row,dict) or set(row)!={'client_id','active_tokens','scopes'} or not isinstance(row['client_id'],str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,128}',row['client_id']) or type(row['active_tokens']) is not int or row['active_tokens']<0 or not isinstance(row['scopes'],dict) or len(row['scopes'])>1000 or any(not isinstance(k,str) or not k or type(v) is not int or not 0<=v<=row['active_tokens'] for k,v in row['scopes'].items()):raise ValueError('Invalid scope inventory')
    return {'client_id':row['client_id'],'active_tokens':row['active_tokens'],'scopes':dict(row['scopes'])}

def scope_coverage(row):
    row=validate_scope_inventory(row);total=row['active_tokens']
    return {k:v/total if total else 0.0 for k,v in row['scopes'].items()}

def unused_scopes(row):
    return tuple(sorted(k for k,v in validate_scope_inventory(row)['scopes'].items() if not v))

def fully_covered_scopes(row):
    row=validate_scope_inventory(row)
    return tuple(sorted(k for k,v in row['scopes'].items() if v and v==row['active_tokens']))

def scope_inventory_diff(before,after):
    a,b=validate_scope_inventory(before),validate_scope_inventory(after)
    if a['client_id']!=b['client_id']:raise ValueError('Client mismatch')
    return {'token_delta':b['active_tokens']-a['active_tokens'],'scope_delta':{k:b['scopes'].get(k,0)-a['scopes'].get(k,0) for k in sorted(a['scopes'].keys()|b['scopes'].keys())}}

def scope_capacity(row,limits):
    row=validate_scope_inventory(row)
    if not isinstance(limits,dict) or not limits.keys()<=row['scopes'].keys() or any(type(v) is not int or v<0 for v in limits.values()):raise ValueError('Invalid scope capacity')
    return {k:max(0,row['scopes'][k]-v) for k,v in limits.items()}

def require_scope_capacity(row,limits):
    if any(scope_capacity(row,limits).values()):raise ValueError('Scope capacity exceeded')
    return row

def require_unused_scopes(row,names):
    row=validate_scope_inventory(row)
    if not isinstance(names,(tuple,list)) or not names or len(set(names))!=len(names) or not set(names)<=row['scopes'].keys():raise ValueError('Invalid scope selection')
    if any(row['scopes'][n] for n in names):raise RuntimeError('Scope still has active grants')
    return tuple(names)

def scope_inventory_report(row):
    row=validate_scope_inventory(row)
    return {**row,'coverage':scope_coverage(row),'unused':unused_scopes(row),'full_coverage':fully_covered_scopes(row)}

def inspect_scope_capacity(service,actor,client_id,authorize,*,limits,**options):
    row=scope_inventory(service,actor,client_id,authorize,**options);require_scope_capacity(row,limits)
    return scope_inventory_report(row)


def scope_inventory_batch(service,actor,client_ids,authorize,*,limit=5000,now=None):
    """Read selected clients in one query under a shared active-grant budget."""
    if not isinstance(service,MachineCredentials) or not callable(authorize):
        raise TypeError("Credentials and policy required")
    if (not isinstance(client_ids,(list,tuple)) or not 1<=len(client_ids)<=100
            or any(not isinstance(k,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}",k) for k in client_ids)
            or len(set(client_ids))!=len(client_ids)):
        raise ValueError("Invalid client selection")
    ids=tuple(client_ids)
    if type(limit) is not int or not 1<=limit<=5000:
        raise ValueError("Invalid inventory budget")
    stamp=int(time.time()) if now is None else now
    if type(stamp) is not int or not 0<=stamp<2**63:
        raise ValueError("Invalid time")
    if actor is None or any(sync_call(authorize,actor,k) is not True for k in ids):
        raise PermissionError("Inventory denied")
    if any(k not in service.clients for k in ids):
        raise ValueError("Unknown configured client")
    scopes={k:frozenset(service.clients[k].scopes) for k in ids}
    result={k:{"client_id":k,"active_tokens":0,"scopes":dict.fromkeys(sorted(scopes[k]),0)} for k in ids}
    with service.db.transaction() as session:
        rows=session.execute(select(MachineGrant.client_id,MachineGrant.scopes).where(
            MachineGrant.client_id.in_(ids),MachineGrant.expires>stamp).limit(limit+1)).all()
    if len(rows)>limit:
        raise ValueError("Inventory budget exceeded")
    for key,value in rows:
        if not isinstance(value,str) or len(value)>1024:
            raise ValueError("Invalid grant")
        row=result[key]
        row["active_tokens"]+=1
        for name in set(value.split())&scopes[key]:
            row["scopes"][name]+=1
    return result


def scope_inventory_batch_report(service,actor,client_ids,authorize,**options):
    rows=scope_inventory_batch(service,actor,client_ids,authorize,**options)
    return {"clients":{k:scope_inventory_report(v) for k,v in rows.items()},
            "active_tokens":sum(v["active_tokens"] for v in rows.values())}


def scope_retirement_report(rows,names):
    """Report clients with active grants for the proposed retired scopes."""
    if not isinstance(rows,dict) or len(rows)>100:
        raise ValueError("Invalid client inventory")
    if not isinstance(names,(list,tuple)) or not 1<=len(names)<=100 or any(not isinstance(n,str) or not n for n in names) or len(set(names))!=len(names):
        raise ValueError("Invalid scope selection")
    clients={}
    for key,value in rows.items():
        row=validate_scope_inventory(value)
        if key!=row["client_id"]:raise ValueError("Client identity mismatch")
        clients[key]={name:row["scopes"][name] for name in names if name in row["scopes"] and row["scopes"][name]}
    blocked=tuple(key for key,value in clients.items() if value)
    return {"ready":not blocked,"blocked_clients":blocked,"active_scope_grants":clients,
            "scope_totals":{name:sum(value.get(name,0) for value in clients.values()) for name in names}}
