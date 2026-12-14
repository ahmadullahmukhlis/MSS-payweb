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
