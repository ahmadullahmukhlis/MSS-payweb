"""Aggregate active grants by effective scope for a single authorized client."""
import time,re
from collections import Counter
from sqlalchemy import select
from .passport_machine import MachineCredentials,MachineGrant
def scope_inventory(service,actor,client_id,authorize,*,limit=1000,now=None):
    if not isinstance(service,MachineCredentials) or not callable(authorize):raise TypeError("Credentials and policy required")
    if not isinstance(client_id,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}",client_id):raise ValueError("Invalid client")
    if actor is None or authorize(actor,client_id) is not True:raise PermissionError("Inventory denied")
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
