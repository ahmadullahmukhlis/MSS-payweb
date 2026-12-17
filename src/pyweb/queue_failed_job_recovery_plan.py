from sqlalchemy import select
from .queue import Job

class Recovery:
    def __init__(self,queue):self.queue=queue
    def plan(self,name,*,after=0,limit=50):
        if not isinstance(name,str) or not name or type(after) is not int or after<0 or type(limit) is not int or not 1<=limit<=100:raise ValueError("Invalid recovery selection")
        with self.queue.db.transaction() as s:
            rows=s.scalars(select(Job.id).where(Job.name==name,Job.state=="failed",Job.id>after).order_by(Job.id).limit(limit))
            return tuple(rows)
    def apply(self,name,identities,*,confirmed=False):
        ids=tuple(dict.fromkeys(identities))
        if confirmed is not True:raise PermissionError("Explicit confirmation required")
        if not isinstance(name,str) or not name or not 1<=len(ids)<=100 or any(type(x) is not int or x<1 for x in ids):raise ValueError("Invalid recovery plan")
        with self.queue.db.transaction() as s:
            valid=set(s.scalars(select(Job.id).where(Job.id.in_(ids),Job.name==name,Job.state=="failed")))
        return {id:self.queue.retry(id) if id in valid else False for id in ids}

    def validate_identities(self,identities):
        if not isinstance(identities,(tuple,list)) or not 1<=len(identities)<=100 or any(type(i) is not int or i<1 for i in identities) or len(set(identities))!=len(identities):raise ValueError("Invalid recovery selection")
        return tuple(identities)

    def preview(self,name,*,after=0,limit=50):
        ids=self.plan(name,after=after,limit=limit)
        return {"name":name,"identities":ids,"count":len(ids),"next_cursor":ids[-1] if len(ids)==limit else None}

    def plan_pages(self,name,*,after=0,limit=50,max_pages=10):
        if type(max_pages) is not int or not 1<=max_pages<=100:raise ValueError("Invalid page budget")
        for _ in range(max_pages):
            ids=self.plan(name,after=after,limit=limit)
            if not ids:return
            if any(i<=after for i in ids) or tuple(sorted(set(ids)))!=ids:raise ValueError("Invalid recovery cursor")
            yield ids
            if len(ids)<limit:return
            after=ids[-1]

    def select_pending_retries(self,name,identities):
        ids=self.validate_identities(identities)
        if not isinstance(name,str) or not name:raise ValueError("Invalid handler")
        with self.queue.db.transaction() as s:
            valid=set(s.scalars(select(Job.id).where(Job.id.in_(ids),Job.name==name,Job.state=="failed")))
        return tuple(i for i in ids if i in valid)

    def apply_checked(self,name,identities,*,confirmed=False):
        ids=self.validate_identities(identities)
        if confirmed is not True:raise PermissionError("Explicit confirmation required")
        return self.apply(name,ids,confirmed=True)

    @staticmethod
    def successful_ids(results):
        return tuple(i for i,ok in results.items() if ok is True)

    @staticmethod
    def unrecovered_ids(results):
        return tuple(i for i,ok in results.items() if ok is not True)

    def result_report(self,results):
        return {"selected":len(results),"retried":self.successful_ids(results),"unrecovered":self.unrecovered_ids(results)}

    def apply_report(self,name,identities,*,confirmed=False):
        return self.result_report(self.apply_checked(name,identities,confirmed=confirmed))

    def require_recovered(self,results):
        if self.unrecovered_ids(results):raise RuntimeError("Some jobs were not recovered")
        return self.result_report(results)

