"""Operator-side machine token inventory and revocation without credential disclosure."""
import re,time
from sqlalchemy import select,func,delete
from .passport_machine import MachineGrant,MachineCredentials

class MachineClientAdmin:
    def __init__(self,credentials,authorize):
        if not isinstance(credentials,MachineCredentials) or not callable(authorize):
            raise TypeError("Machine credentials and policy required")
        self.credentials,self.authorize=credentials,authorize

    def _permit(self,actor,client_id,action):
        if not isinstance(client_id,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}",client_id):
            raise ValueError("Invalid machine client")
        if actor is None or self.authorize(actor,client_id,action) is not True:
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
