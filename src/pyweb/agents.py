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
        if not isinstance(collection,str) or not collection.strip() or len(collection)>120:
            raise ValueError('Invalid collection')
        if type(max_records) is not int or not 1<=max_records<=1000000:
            raise ValueError('Invalid search capacity')
        self.db,self.collection,self.max_records=db,collection,max_records
    def put(self,key,vector,text):
        if not isinstance(key,str) or not key.strip() or len(key)>180 or not isinstance(text,str) or len(text)>100000:
            raise ValueError('Invalid record')
        v=self.normalize(vector)
        with self.db.transaction() as s: s.merge(VectorRecord(collection=self.collection,key=key,vector=json.dumps(v),text=text))
    def put_many(self,items):
        if not isinstance(items,(list,tuple)) or not 1<=len(items)<=500:raise ValueError("Invalid vector batch")
        rows=[];keys=set()
        for item in items:
            if not isinstance(item,(list,tuple)) or len(item)!=3:raise ValueError("Invalid vector item")
            key,vector,text=item
            if not isinstance(key,str) or not 1<=len(key)<=180 or not key.strip() or key in keys or not isinstance(text,str) or len(text)>100000:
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
        if not isinstance(key,str) or not key.strip() or len(key)>180:
            raise ValueError('Invalid record key')
        with self.db.transaction() as s: return bool(s.execute(delete(VectorRecord).where(VectorRecord.collection==self.collection,VectorRecord.key==key)).rowcount)



    def record(self,key):
        if not isinstance(key,str) or not 1<=len(key)<=180:
            raise ValueError("Invalid record key")
        with self.db.transaction() as s:
            row=s.get(VectorRecord,(self.collection,key))
            if row is None:
                return None
            return {"id":row.key,"vector":self.normalize(json.loads(row.vector)),"text":row.text}

    def records(self,keys):
        if not isinstance(keys,(list,tuple)) or len(keys)>100 or any(not isinstance(k,str) or not 1<=len(k)<=180 for k in keys) or len(set(keys))!=len(keys):
            raise ValueError("Invalid record selection")
        with self.db.transaction() as s:
            rows=s.scalars(select(VectorRecord).where(VectorRecord.collection==self.collection,VectorRecord.key.in_(keys)))
            found={row.key:{"id":row.key,"vector":self.normalize(json.loads(row.vector)),"text":row.text} for row in rows}
        return {key:found.get(key) for key in keys}

    def search_selected(self,vector,keys,*,limit=5,min_score=None):
        if type(limit) is not int or not 1<=limit<=100:
            raise ValueError("Invalid limit")
        if min_score is not None and (type(min_score) not in (int,float) or not -1<=min_score<=1):
            raise ValueError("Invalid similarity threshold")
        normalized=self.normalize(vector)
        rows=self.records(keys)
        hits=[]
        for key,row in rows.items():
            if row is None:continue
            score=max(-1.,min(1.,math.fsum(a*b for a,b in zip(normalized,row["vector"]))))
            if min_score is None or score>=min_score:
                hits.append({"id":key,"text":row["text"],"score":score})
        return sorted(hits,key=lambda item:(-item["score"],item["id"]))[:limit]

    def missing_records(self,keys):
        return tuple(k for k,v in self.records(keys).items() if v is None)

    def keys_page(self,*,after="",limit=100):
        if not isinstance(after,str) or len(after)>180 or type(limit) is not int or not 1<=limit<=500:
            raise ValueError("Invalid record page")
        with self.db.transaction() as s:
            rows=list(s.scalars(select(VectorRecord.key).where(VectorRecord.collection==self.collection,VectorRecord.key>after).order_by(VectorRecord.key).limit(limit+1)))
        return {"keys":tuple(rows[:limit]),"next_cursor":rows[limit-1] if len(rows)>limit else None}

    def export_page(self,*,after="",limit=100,max_bytes=1048576):
        if type(max_bytes) is not int or not 2<=max_bytes<=1048576:raise ValueError("Invalid export budget")
        if type(limit) is not int or not 1<=limit<=100:raise ValueError("Invalid export limit")
        page=self.keys_page(after=after,limit=limit)
        rows=self.records(list(page["keys"]))
        result=[];used=2;cursor=after
        for key in page["keys"]:
            row=rows[key]
            if row is None:raise RuntimeError("Collection changed during export")
            cost=len(json.dumps(row,ensure_ascii=False,allow_nan=False).encode("utf-8"))+bool(result)
            if used+cost>max_bytes:
                if not result:raise ValueError("Record exceeds export budget")
                return {"records":result,"next_cursor":cursor}
            used+=cost;result.append(row);cursor=key
        return {"records":result,"next_cursor":page["next_cursor"]}

    def import_page(self,records,*,max_bytes=1048576):
        if type(max_bytes) is not int or not 2<=max_bytes<=1048576:raise ValueError("Invalid import budget")
        if not isinstance(records,(list,tuple)) or not 1<=len(records)<=100:raise ValueError("Invalid import page")
        rows=[];seen=set();used=2
        for row in records:
            if not isinstance(row,dict) or set(row)!={"id","vector","text"}:raise ValueError("Invalid import record")
            key,text=row["id"],row["text"]
            if not isinstance(key,str) or not key.strip() or len(key)>180 or key in seen or not isinstance(text,str):raise ValueError("Invalid import record")
            vector=self.normalize(row["vector"])
            used+=len(json.dumps(row,allow_nan=False,ensure_ascii=False).encode("utf-8"))+bool(rows)
            if used>max_bytes:raise ValueError("Import budget exceeded")
            rows.append((key,vector,text));seen.add(key)
        return self.put_many(rows)

    def remove_many(self,keys):
        if not isinstance(keys,(list,tuple)) or len(keys)>500 or any(not isinstance(k,str) or not 1<=len(k)<=180 for k in keys) or len(set(keys))!=len(keys):
            raise ValueError("Invalid record selection")
        with self.db.transaction() as s:
            return s.execute(delete(VectorRecord).where(VectorRecord.collection==self.collection,VectorRecord.key.in_(keys))).rowcount

    def remove_selected(self,keys,*,confirmed=False):
        if confirmed is not True:raise PermissionError("Removal confirmation required")
        if not isinstance(keys,(list,tuple)) or not 1<=len(keys)<=100 or any(not isinstance(k,str) or not k.strip() or len(k)>180 for k in keys) or len(set(keys))!=len(keys):
            raise ValueError("Invalid record selection")
        class MissingRecord(Exception):pass
        try:
            with self.db.transaction() as s:
                count=s.execute(delete(VectorRecord).where(VectorRecord.collection==self.collection,VectorRecord.key.in_(keys))).rowcount
                if count!=len(keys):raise MissingRecord()
            return True
        except MissingRecord:
            return False

    def replace_text(self,key,text):
        from sqlalchemy import update
        if not isinstance(key,str) or not 1<=len(key)<=180 or not isinstance(text,str) or len(text)>100000:
            raise ValueError("Invalid record")
        with self.db.transaction() as s:
            return s.execute(update(VectorRecord).where(VectorRecord.collection==self.collection,VectorRecord.key==key).values(text=text)).rowcount==1

    def replace_vector(self,key,vector):
        from sqlalchemy import update
        if not isinstance(key,str) or not 1<=len(key)<=180:
            raise ValueError("Invalid record key")
        value=json.dumps(self.normalize(vector))
        with self.db.transaction() as s:
            return s.execute(update(VectorRecord).where(VectorRecord.collection==self.collection,VectorRecord.key==key).values(vector=value)).rowcount==1

    def insert_if_absent(self,key,vector,text):
        """Insert without replacing existing evidence, including concurrent inserts."""
        from sqlalchemy.exc import IntegrityError
        if not isinstance(key,str) or not key.strip() or len(key)>180:
            raise ValueError("Invalid record key")
        if not isinstance(text,str) or len(text.encode("utf-8"))>65536:
            raise ValueError("Invalid record text")
        encoded=json.dumps(self.normalize(vector),allow_nan=False)
        try:
            with self.db.transaction() as s:
                if s.get(VectorRecord,(self.collection,key)) is not None:
                    return False
                s.add(VectorRecord(collection=self.collection,key=key,vector=encoded,text=text))
                s.flush()
            return True
        except IntegrityError:
            # Only treat an actual existing record as a duplicate.
            if self.contains(key):
                return False
            raise

    def replace_if_text(self,key,expected_text,vector,text):
        """Update both content and embedding only if the expected content is current."""
        from sqlalchemy import update
        if not isinstance(key,str) or not key.strip() or len(key)>180:
            raise ValueError("Invalid record key")
        if any(not isinstance(v,str) or len(v.encode("utf-8"))>100000 for v in (expected_text,text)):
            raise ValueError("Invalid record text")
        encoded=json.dumps(self.normalize(vector))
        with self.db.transaction() as s:
            stmt=update(VectorRecord).where(VectorRecord.collection==self.collection,VectorRecord.key==key,VectorRecord.text==expected_text).values(text=text,vector=encoded)
            return s.execute(stmt).rowcount==1

    def rename_record(self,key,new_key):
        from sqlalchemy import update
        for value in (key,new_key):
            if not isinstance(value,str) or not value.strip() or len(value)>180:
                raise ValueError("Invalid record key")
        if key==new_key:return self.contains(key)
        from sqlalchemy.exc import IntegrityError
        try:
            with self.db.transaction() as s:
                if s.get(VectorRecord,(self.collection,new_key)) is not None:return False
                return s.execute(update(VectorRecord).where(VectorRecord.collection==self.collection,VectorRecord.key==key).values(key=new_key)).rowcount==1
        except IntegrityError:
            return False

    def score_record(self,key,vector):
        v=self.normalize(vector)
        row=self.record(key)
        if row is None:
            raise KeyError(key)
        return max(-1.0,min(1.0,math.fsum(a*b for a,b in zip(v,row["vector"]))))

    def remaining_search_capacity(self):
        return max(0,self.max_records-self.count())

    def copy_record_to(self,key,destination,*,new_key=None):
        if not isinstance(destination,PersistentVectorIndex) or destination.dimensions!=self.dimensions:
            raise ValueError("Incompatible destination index")
        row=self.record(key)
        if row is None:
            raise KeyError(key)
        target=key if new_key is None else new_key
        if not isinstance(target,str) or not 1<=len(target)<=180:
            raise ValueError("Invalid destination key")
        destination.put(target,row["vector"],row["text"])
        return target


from .agent_tools import Agent, AgentTool
