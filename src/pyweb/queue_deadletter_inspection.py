from sqlalchemy import select
from .queue import Job

class DeadLetters:
    def __init__(self,queue):
        self.queue=queue
    def list(self,*,after=0,limit=50):
        if type(after) is not int or after<0 or type(limit) is not int or not 1<=limit<=200:raise ValueError("Invalid cursor")
        with self.queue.db.transaction() as s:
            rows=s.scalars(select(Job).where(Job.state=="failed",Job.id>after).order_by(Job.id).limit(limit))
            return [{"id":r.id,"name":r.name,"attempts":r.attempts,"error":r.error} for r in rows]
    def replay(self,identities):
        ids=list(dict.fromkeys(identities))
        if not 1<=len(ids)<=100 or any(type(x) is not int or x<1 for x in ids):raise ValueError("Invalid job IDs")
        return {id:self.queue.retry(id) for id in ids}

    def metadata_page(self,*,after=0,limit=50):
        return [{k:r[k] for k in ("id","name","attempts")} for r in self.list(after=after,limit=limit)]

    def page_report(self,*,after=0,limit=50):
        rows=self.metadata_page(after=after,limit=limit)
        return {"items":rows,"count":len(rows),"next_cursor":rows[-1]["id"] if len(rows)==limit else None}

    def iter_metadata_pages(self,*,after=0,limit=50,max_pages=10):
        if type(max_pages) is not int or not 1<=max_pages<=100:raise ValueError("Invalid page budget")
        for _ in range(max_pages):
            page=self.page_report(after=after,limit=limit)
            ids=[r["id"] for r in page["items"]]
            if ids!=sorted(set(ids)) or any(i<=after for i in ids):raise ValueError("Invalid cursor progression")
            yield page
            if page["next_cursor"] is None:return
            after=page["next_cursor"]

    @staticmethod
    def handler_counts(rows):
        from collections import Counter
        return dict(Counter(r["name"] for r in rows))

    @staticmethod
    def attempt_counts(rows):
        from collections import Counter
        return dict(Counter(r["attempts"] for r in rows))

    @staticmethod
    def high_attempt_ids(rows,minimum):
        if type(minimum) is not int or minimum<0:raise ValueError("Invalid threshold")
        return tuple(r["id"] for r in rows if r["attempts"]>=minimum)

    def inspect_report(self,*,after=0,limit=50):
        page=self.page_report(after=after,limit=limit)
        return {**page,"handlers":self.handler_counts(page["items"]),"attempts":self.attempt_counts(page["items"])}

    @staticmethod
    def validate_replay_ids(ids):
        if not isinstance(ids,(tuple,list)) or not 1<=len(ids)<=100 or any(type(i) is not int or i<1 for i in ids) or len(set(ids))!=len(ids):raise ValueError("Invalid replay IDs")
        return tuple(ids)

    def replay_confirmed(self,ids,*,confirmed=False):
        if confirmed is not True:raise PermissionError("Explicit confirmation required")
        return self.replay(self.validate_replay_ids(ids))

    def replay_report(self,ids,*,confirmed=False):
        result=self.replay_confirmed(ids,confirmed=confirmed)
        return {"retried":tuple(i for i,v in result.items() if v is True),"unrecovered":tuple(i for i,v in result.items() if v is not True)}

