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
