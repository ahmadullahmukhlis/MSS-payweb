"""Operator-side machine token inventory and revocation without credential disclosure."""
import re,time
from sqlalchemy import select,func,delete
from .passport_machine import MachineGrant,MachineCredentials
from .orm_tools import sync_call

class MachineClientAdmin:
    def __init__(self,credentials,authorize):
        if not isinstance(credentials,MachineCredentials) or not callable(authorize):
            raise TypeError("Machine credentials and policy required")
        self.credentials,self.authorize=credentials,authorize

    def _permit(self,actor,client_id,action):
        if not isinstance(client_id,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}",client_id):
            raise ValueError("Invalid machine client")
        if actor is None or sync_call(self.authorize,actor,client_id,action) is not True:
            raise PermissionError("Machine client access denied")

    def inventory(self,actor,client_id):
        self._permit(actor,client_id,"inventory")
        with self.credentials.db.transaction() as s:
            count,latest=s.execute(select(func.count(),func.max(MachineGrant.expires)).where(
                MachineGrant.client_id==client_id,MachineGrant.expires>int(time.time()))).one()
        return {"client_id":client_id,"active_tokens":count,"latest_expiry":latest}

    def revoke_all(self,actor,client_id):
        self._permit(actor,client_id,"revoke")
        with self.credentials.db.transaction() as s:
            return s.execute(delete(MachineGrant).where(MachineGrant.client_id==client_id)).rowcount

def machine_client_selection(clients,*,maximum=100):
    from itertools import islice
    if isinstance(clients,(str,bytes)) or type(maximum) is not int or not 1<=maximum<=500:raise ValueError('Invalid selection')
    rows=tuple(islice(clients,maximum+1))
    if len(rows)>maximum or any(not isinstance(c,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,128}',c) for c in rows) or len(set(rows))!=len(rows):raise ValueError('Invalid client selection')
    return rows

def machine_admin_time(now=None):
    stamp=int(time.time()) if now is None else now
    if type(stamp) is not int or not 0<=stamp<2**63:raise ValueError('Invalid time')
    return stamp

def machine_authorize_selection(admin,actor,clients,action):
    rows=machine_client_selection(clients)
    if action not in ('inventory','revoke'):raise ValueError('Invalid action')
    for client in rows:admin._permit(actor,client,action)
    return rows

def machine_expiry_inventory(admin,actor,clients,*,now=None):
    from sqlalchemy import case
    rows=machine_authorize_selection(admin,actor,clients,'inventory');stamp=machine_admin_time(now)
    if not rows:return {}
    stmt=select(MachineGrant.client_id,func.count(),func.sum(case((MachineGrant.expires>stamp,1),else_=0)),func.max(case((MachineGrant.expires>stamp,MachineGrant.expires),else_=None))).where(MachineGrant.client_id.in_(rows)).group_by(MachineGrant.client_id)
    with admin.credentials.db.transaction() as s:found={r[0]:{'total':r[1],'active':r[2],'expired':r[1]-r[2],'latest_expiry':r[3]} for r in s.execute(stmt)}
    return {c:found.get(c,{'total':0,'active':0,'expired':0,'latest_expiry':None}) for c in rows}

def machine_expiry_totals(inventory):
    return {k:sum(r[k] for r in inventory.values()) for k in ('total','active','expired')}

def machine_expiry_report(admin,actor,clients,*,now=None):
    rows=machine_expiry_inventory(admin,actor,clients,now=now)
    return {'clients':rows,'totals':machine_expiry_totals(rows)}

def machine_prune_expired(admin,actor,clients,*,limit=250,now=None):
    from sqlalchemy import inspect
    rows=machine_authorize_selection(admin,actor,clients,'revoke');stamp=machine_admin_time(now)
    if type(limit) is not int or not 1<=limit<=500:raise ValueError('Invalid prune limit')
    if not rows:return {'removed':0,'more':False}
    keys=inspect(MachineGrant).primary_key
    if len(keys)!=1:raise RuntimeError('Expected single grant key')
    key=keys[0];condition=(MachineGrant.client_id.in_(rows),MachineGrant.expires<=stamp)
    with admin.credentials.db.transaction() as s:
        ids=list(s.scalars(select(key).where(*condition).order_by(key).limit(limit+1)))
        count=s.execute(delete(MachineGrant).where(*condition,key.in_(ids[:limit]))).rowcount if ids else 0
    return {'removed':count,'more':len(ids)>limit}

def machine_prune_batches(admin,actor,clients,*,limit=250,max_batches=10,now=None):
    if type(max_batches) is not int or not 1<=max_batches<=100:raise ValueError('Invalid batch budget')
    rows=machine_client_selection(clients);stamp=machine_admin_time(now);total=0
    for i in range(max_batches):
        result=machine_prune_expired(admin,actor,rows,limit=limit,now=stamp);total+=result['removed']
        if not result['more'] or not result['removed']:return {'removed':total,'batches':i+1,'more':result['more']}
    return {'removed':total,'batches':max_batches,'more':True}

def machine_prune_preview(admin,actor,clients,*,now=None):
    rows=machine_authorize_selection(admin,actor,clients,'revoke')
    return machine_expiry_report(admin,actor,rows,now=now)['totals']['expired']

def machine_prune_require_complete(report):
    if report['more']:raise RuntimeError('Prune budget exhausted')
    return report
