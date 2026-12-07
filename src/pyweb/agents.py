"""Persistent exact cosine search and bounded, explicit agent tool invocation."""
import json, math
from sqlalchemy import String, Text, select, delete
from sqlalchemy.orm import Mapped, mapped_column
from .database import Model
from .ai import VectorIndex

class VectorRecord(Model):
    __tablename__='pyweb_vectors'
    collection: Mapped[str]=mapped_column(String(120),primary_key=True)
    key: Mapped[str]=mapped_column(String(180),primary_key=True)
    vector: Mapped[str]=mapped_column(Text)
    text: Mapped[str]=mapped_column(Text)

class PersistentVectorIndex(VectorIndex):
    def __init__(self,db,collection,dimensions,max_records=10000):
        super().__init__(dimensions)
        if not collection or len(collection)>120 or max_records<1: raise ValueError('Invalid collection')
        self.db,self.collection,self.max_records=db,collection,max_records
    def put(self,key,vector,text):
        if not key or len(key)>180 or len(text)>100000: raise ValueError('Invalid record')
        v=self.normalize(vector)
        with self.db.transaction() as s: s.merge(VectorRecord(collection=self.collection,key=key,vector=json.dumps(v),text=text))
    def search(self,vector,limit=5):
        if not 1<=limit<=100: raise ValueError('Invalid limit')
        v=self.normalize(vector)
        with self.db.transaction() as s:
            rows=list(s.scalars(select(VectorRecord).where(VectorRecord.collection==self.collection).limit(self.max_records+1)))
            if len(rows)>self.max_records: raise ValueError('Collection exceeds exact-search capacity; use a vector database')
            hits=[]
            for row in rows:
                w=self.normalize(json.loads(row.vector))
                hits.append({'id':row.key,'text':row.text,'score':sum(a*b for a,b in zip(v,w))})
            return sorted(hits,key=lambda x:(-x['score'],x['id']))[:limit]
    def remove(self,key):
        with self.db.transaction() as s: return bool(s.execute(delete(VectorRecord).where(VectorRecord.collection==self.collection,VectorRecord.key==key)).rowcount)


from .agent_tools import Agent, AgentTool
