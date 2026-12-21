import json
from sqlalchemy import String,Integer,Text,update
from sqlalchemy.orm import Mapped,mapped_column
from .database import Model

class Checkpoint(Model):
    __tablename__="pyweb_agent_checkpoints"
    owner:Mapped[str]=mapped_column(String(160),primary_key=True)
    run_id:Mapped[str]=mapped_column(String(64),primary_key=True)
    version:Mapped[int]=mapped_column(Integer)
    state:Mapped[str]=mapped_column(Text)

class Checkpoints:
    def __init__(self,db):self.db=db
    def encode(self,state):
        raw=json.dumps(state,allow_nan=False)
        if len(raw.encode())>262144:raise ValueError("Checkpoint too large")
        return raw
    def start(self,owner,run_id,state):
        if not isinstance(owner,str) or not 1<=len(owner)<=160 or not isinstance(run_id,str) or not 1<=len(run_id)<=64:raise ValueError("Invalid checkpoint identity")
        with self.db.transaction() as s:s.add(Checkpoint(owner=owner,run_id=run_id,version=0,state=self.encode(state)))
    def save(self,owner,run_id,version,state):
        if type(version) is not int or version<0:raise ValueError("Invalid version")
        with self.db.transaction() as s:
            return s.execute(update(Checkpoint).where(Checkpoint.owner==owner,Checkpoint.run_id==run_id,Checkpoint.version==version).values(version=version+1,state=self.encode(state))).rowcount==1
    def load(self,owner,run_id):
        with self.db.transaction() as s:
            row=s.get(Checkpoint,(owner,run_id))
            return None if row is None else (row.version,json.loads(row.state))

class CheckpointService:
    """Authorization is supplied by the host application's trusted policy."""
    def __init__(self,store,authorize):
        if not callable(authorize):raise TypeError("Expected authorization policy")
        self.store,self.authorize=store,authorize

    def require(self,actor,owner,run_id,action):
        from .orm_tools import sync_call
        if not isinstance(owner,str) or not 1<=len(owner)<=160 or not isinstance(run_id,str) or not 1<=len(run_id)<=64:raise ValueError("Invalid checkpoint identity")
        if actor is None or sync_call(self.authorize,actor,owner,run_id,action) is not True:raise PermissionError("Checkpoint denied")

    def create(self,actor,owner,run_id,state):
        self.require(actor,owner,run_id,"create")
        self.store.start(owner,run_id,state)
        return 0

    def read(self,actor,owner,run_id):
        self.require(actor,owner,run_id,"read")
        return self.store.load(owner,run_id)

    def require_existing(self,actor,owner,run_id):
        row=self.read(actor,owner,run_id)
        if row is None:raise LookupError("Checkpoint not found")
        return row

    def replace(self,actor,owner,run_id,version,state):
        self.require(actor,owner,run_id,"write")
        if type(version) is not int or not 0<=version<2**31-1:raise ValueError("Invalid version")
        if not self.store.save(owner,run_id,version,state):raise RuntimeError("Checkpoint conflict")
        return version+1

    def transform(self,actor,owner,run_id,callback):
        from .orm_tools import sync_call
        self.require(actor,owner,run_id,"write")
        version,state=self.require_existing(actor,owner,run_id)
        new=sync_call(callback,state)
        return self.replace(actor,owner,run_id,version,new)

    def merge_object(self,actor,owner,run_id,patch):
        if not isinstance(patch,dict):raise ValueError("Expected patch")
        def transform(state):
            if not isinstance(state,dict):raise ValueError("Expected object state")
            return {**state,**patch}
        return self.transform(actor,owner,run_id,transform)

    def delete(self,actor,owner,run_id,version):
        from sqlalchemy import delete
        self.require(actor,owner,run_id,"delete")
        if type(version) is not int or version<0:raise ValueError("Invalid version")
        with self.store.db.transaction() as s:
            return s.execute(delete(Checkpoint).where(Checkpoint.owner==owner,Checkpoint.run_id==run_id,Checkpoint.version==version)).rowcount==1

    def copy(self,actor,owner,source,destination):
        _,state=self.require_existing(actor,owner,source)
        return self.create(actor,owner,destination,state)

    def metadata(self,actor,owner,run_id):
        version,state=self.require_existing(actor,owner,run_id)
        return {"version":version,"bytes":len(self.store.encode(state).encode())}
