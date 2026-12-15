"""Persistent exact cosine search and bounded, explicit agent tool invocation."""
import json, math
from sqlalchemy import String, Text, select, delete, func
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
    def put_many(self,items):
        if not isinstance(items,(list,tuple)) or not 1<=len(items)<=500:raise ValueError("Invalid vector batch")
        rows=[];keys=set()
        for item in items:
            if not isinstance(item,(list,tuple)) or len(item)!=3:raise ValueError("Invalid vector item")
            key,vector,text=item
            if not isinstance(key,str) or not 1<=len(key)<=180 or key in keys or not isinstance(text,str) or len(text)>100000:
                raise ValueError("Invalid vector record")
            keys.add(key)
            rows.append(VectorRecord(collection=self.collection,key=key,vector=json.dumps(self.normalize(vector)),text=text))
        with self.db.transaction() as s:
            for row in rows:s.merge(row)
        return len(rows)

    def search(self,vector,limit=5,*,min_score=None):
        if type(limit) is not int or not 1<=limit<=100: raise ValueError('Invalid limit')
        if min_score is not None and (type(min_score) not in (int,float) or not -1<=min_score<=1):raise ValueError("Invalid similarity threshold")
        v=self.normalize(vector)
        with self.db.transaction() as s:
            rows=list(s.scalars(select(VectorRecord).where(VectorRecord.collection==self.collection).limit(self.max_records+1)))
            if len(rows)>self.max_records: raise ValueError('Collection exceeds exact-search capacity; use a vector database')
            hits=[]
            for row in rows:
                w=self.normalize(json.loads(row.vector))
                score=max(-1.,min(1.,sum(a*b for a,b in zip(v,w))))
                if min_score is None or score>=min_score:hits.append({'id':row.key,'text':row.text,'score':score})
            return sorted(hits,key=lambda x:(-x['score'],x['id']))[:limit]
    def count(self):
        with self.db.transaction() as s:
            return s.scalar(select(func.count()).select_from(VectorRecord).where(VectorRecord.collection==self.collection))

    def contains(self,key):
        if not isinstance(key,str) or not 1<=len(key)<=180:raise ValueError("Invalid record key")
        with self.db.transaction() as s:
            return bool(s.scalar(select(VectorRecord.key).where(VectorRecord.collection==self.collection,VectorRecord.key==key)))

    def clear(self):
        with self.db.transaction() as s:
            return s.execute(delete(VectorRecord).where(VectorRecord.collection==self.collection)).rowcount

    def remove(self,key):
        with self.db.transaction() as s: return bool(s.execute(delete(VectorRecord).where(VectorRecord.collection==self.collection,VectorRecord.key==key)).rowcount)


from .agent_tools import Agent, AgentTool
