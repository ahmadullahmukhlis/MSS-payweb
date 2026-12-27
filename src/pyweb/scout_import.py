"""Explicit scoped ORM import into Scout's existing Meilisearch engine."""
import time
import math
from sqlalchemy import select,inspect
from .scout import MeiliEngine,_key
from .scout_collection_engine import CollectionEngine
from .database import Model
from .orm_tools import sync_call

class ModelImport:
    def __init__(self,db,engine,model,scope,project):
        if not isinstance(engine,(MeiliEngine,CollectionEngine)) or not isinstance(model,type) or not issubclass(model,Model) or not callable(scope) or not callable(project):raise TypeError("Engine, model and explicit scope required")
        mapper=inspect(model)
        if len(mapper.primary_key)!=1 or mapper.primary_key[0].type.python_type is not int:raise ValueError("Integer primary key required")
        self.db,self.engine,self.model,self.scope,self.project=db,engine,model,scope,project
        self.pk=getattr(model,mapper.get_property_by_column(mapper.primary_key[0]).key)
    def batch(self,principal,*,after=0,limit=100,through=None):
        if through is not None and (type(through) is not int or type(after) is not int or not after<=through<2**63):raise ValueError('Invalid import upper boundary')
        if type(after) is not int or not 0<=after<2**63 or type(limit) is not int or not 1<=limit<=500:raise ValueError("Invalid batch")
        if principal is None:raise PermissionError('Scope required')
        scope=sync_call(self.scope,principal)
        if scope is None or type(scope) is bool:raise PermissionError("Scope required")
        stmt=select(self.model).where(scope,self.pk>after)
        if through is not None:stmt=stmt.where(self.pk<=through)
        if hasattr(self.model,"deleted_at"):stmt=stmt.where(self.model.deleted_at.is_(None))
        with self.db.transaction() as s:
            rows=list(s.scalars(stmt.order_by(self.pk).limit(limit+1)))
            documents=[]
            for row in rows[:limit]:
                doc=sync_call(self.project,row)
                ident=str(getattr(row,self.pk.key))
                if not isinstance(doc,dict) or doc.get("id")!=ident:raise ValueError("Projection identity mismatch")
                documents.append(doc)
            cursor=getattr(rows[limit-1],self.pk.key) if len(rows)>limit else None
        task=self.engine.index_documents(documents) if documents else None
        return {"count":len(documents),"next_after":cursor,"task":task}
    def run(self,principal,*,after=0,limit=100,max_batches=10,wait=False,through=None):
        if principal is None:raise PermissionError('Scope required')
        if type(after) is not int or not 0<=after<2**63 or type(limit) is not int or not 1<=limit<=500 or type(max_batches) is not int or not 1<=max_batches<=100 or type(wait) is not bool:raise ValueError('Invalid import budget')
        if through is not None and (type(through) is not int or not after<=through<2**63):raise ValueError('Invalid import upper boundary')
        total=0;tasks=[];batches=0
        for _ in range(max_batches):
            page=self.batch(principal,after=after,limit=limit,**({'through':through} if through is not None else {}))
            batches+=1;total+=page['count']
            if page['task'] is not None:
                tasks.append(page['task'])
                if wait:wait_task(self.engine,page['task'])
            cursor=page['next_after']
            if cursor is None:return {'count':total,'tasks':tuple(tasks),'batches':batches,'complete':True,'next_after':None}
            if type(cursor) is not int or not after<cursor<2**63 or through is not None and cursor>=through:raise RuntimeError('Import cursor did not advance')
            after=cursor
        return {'count':total,'tasks':tuple(tasks),'batches':batches,'complete':False,'next_after':after}

def wait_task(engine,uid,*,timeout=30,interval=.25,clock=time.monotonic,sleep=time.sleep):
    if type(timeout) not in (int,float) or not 0<timeout<=120 or type(interval) not in (int,float) or not .05<=interval<=5:
        raise ValueError("Invalid wait")
    if type(uid) is not int or not 0<=uid<2**63:
        raise ValueError("Invalid task identifier")
    if not callable(clock) or not callable(sleep):
        raise TypeError("Clock and sleeper must be callable")
    started=clock()
    if type(started) not in (int,float) or not math.isfinite(started):
        raise ValueError("Invalid clock")
    end=started+timeout
    # Bound attempts even if an injected clock fails to advance.
    max_polls=math.ceil(timeout/interval)+2
    polls=0
    previous=started
    while True:
        polls+=1
        state=engine.task(uid)
        if state=="succeeded":return True
        if state in ("failed","canceled"):raise RuntimeError("Index task unsuccessful")
        if state not in ("enqueued","processing"):raise ValueError("Unknown task status")
        now=clock()
        if type(now) not in (int,float) or not math.isfinite(now) or now<previous:
            raise ValueError("Invalid clock")
        previous=now
        remaining=end-now
        if remaining<=0 or polls>=max_polls:raise TimeoutError("Index task pending")
        sleep(min(remaining,interval))
