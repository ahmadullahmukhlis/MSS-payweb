"""Inspect expired running job leases without revealing payloads or lease tokens."""
import time
from .orm_tools import sync_call
from sqlalchemy import select
from .queue import Queue,Job

def expired_leases(queue,actor,names,authorize,*,after=0,limit=100,now=None,minimum_age=0,minimum_attempts=0):
    if not isinstance(queue,Queue) or not callable(authorize):
        raise TypeError("Queue and explicit policy required")
    if not isinstance(names,(list,tuple)) or not 1<=len(names)<=100:
        raise ValueError("Expected registered job names")
    if any(not isinstance(n,str) or n not in queue.handlers for n in names) or len(set(names))!=len(names):
        raise ValueError("Invalid job names")
    if type(after) is not int or not 0<=after<2**63 or type(limit) is not int or not 1<=limit<=500:
        raise ValueError("Invalid pagination")
    if type(minimum_age) is not int or not 0<=minimum_age<2**63 or type(minimum_attempts) is not int or not 0<=minimum_attempts<2**31:raise ValueError('Invalid lease filters')
    names=tuple(names)
    if actor is None or any(sync_call(authorize,actor,n) is not True for n in names):
        raise PermissionError("Lease inventory denied")
    stamp=int(time.time()) if now is None else now
    if type(stamp) is not int or not 0<=stamp<2**63:raise ValueError("Invalid time")
    stmt=select(Job.id,Job.name,Job.attempts,Job.lease_until).where(Job.id>after,
         Job.name.in_(names),Job.state=="running",Job.lease_until<=stamp-minimum_age,Job.attempts>=minimum_attempts).order_by(Job.id).limit(limit+1)
    with queue.db.transaction() as s:rows=s.execute(stmt).all()
    return {"jobs":[{"id":i,"name":n,"attempts":a,"expired_seconds":stamp-e} for i,n,a,e in rows[:limit]],
            "next_after":rows[limit-1][0] if len(rows)>limit else None}

def lease_page_validate(page):
    if not isinstance(page,dict) or set(page)!={'jobs','next_after'} or not isinstance(page['jobs'],list) or len(page['jobs'])>500:raise ValueError('Invalid lease page')
    ids=[]
    for row in page['jobs']:
        if not isinstance(row,dict) or set(row)!={'id','name','attempts','expired_seconds'} or type(row['id']) is not int or not 1<=row['id']<2**63 or not isinstance(row['name'],str) or not row['name'] or any(type(row[k]) is not int or row[k]<0 for k in ('attempts','expired_seconds')):raise ValueError('Invalid lease row')
        ids.append(row['id'])
    if ids!=sorted(set(ids)) or page['next_after'] is not None and (not ids or type(page['next_after']) is not int or page['next_after']!=ids[-1]):raise ValueError('Invalid lease cursor')
    return page

def lease_page_counts(page):
    from collections import Counter
    return dict(Counter(r['name'] for r in lease_page_validate(page)['jobs']))

def lease_page_oldest(page):
    return max((r['expired_seconds'] for r in lease_page_validate(page)['jobs']),default=None)

def lease_page_aged(page,minimum):
    if type(minimum) is not int or minimum<0:raise ValueError('Invalid age')
    return tuple(dict(r) for r in lease_page_validate(page)['jobs'] if r['expired_seconds']>=minimum)

def lease_page_attempts(page,minimum):
    if type(minimum) is not int or minimum<0:raise ValueError('Invalid attempt count')
    return tuple(dict(r) for r in lease_page_validate(page)['jobs'] if r['attempts']>=minimum)

def lease_pages(queue,actor,names,authorize,*,after=0,limit=100,now=None,max_pages=10,minimum_age=0,minimum_attempts=0):
    if type(max_pages) is not int or not 1<=max_pages<=100:raise ValueError('Invalid page budget')
    stamp=int(time.time()) if now is None else now
    for _ in range(max_pages):
        page=lease_page_validate(expired_leases(queue,actor,names,authorize,after=after,limit=limit,now=stamp,minimum_age=minimum_age,minimum_attempts=minimum_attempts))
        if any(r['id']<=after for r in page['jobs']):raise RuntimeError('Nonadvancing lease page')
        yield page
        if page['next_after'] is None:return
        after=page['next_after']

def lease_snapshot(pages,*,maximum=10000):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=50000:raise ValueError('Invalid snapshot budget')
    rows=[];cursor=None;complete=False;count=0
    for page in islice(pages,101):
        if complete or count>=100:raise ValueError('Invalid page sequence')
        page=lease_page_validate(page);count+=1
        if rows and any(r['id']<=rows[-1]['id'] for r in page['jobs']):raise ValueError('Overlapping lease pages')
        rows.extend(dict(r) for r in page['jobs'])
        if len(rows)>maximum:raise ValueError('Snapshot budget exceeded')
        cursor=page['next_after'];complete=cursor is None
    return {'jobs':tuple(rows),'next_after':cursor,'complete':complete,'pages':count}

def collect_expired_leases(queue,actor,names,authorize,*,maximum=10000,**options):
    return lease_snapshot(lease_pages(queue,actor,names,authorize,**options),maximum=maximum)

def lease_snapshot_report(snapshot):
    from collections import Counter
    if not isinstance(snapshot,dict) or not isinstance(snapshot.get('jobs'),tuple) or type(snapshot.get('complete')) is not bool:raise ValueError('Invalid snapshot')
    rows=snapshot['jobs']
    return {'count':len(rows),'complete':snapshot['complete'],'by_name':dict(Counter(r['name'] for r in rows)),'oldest_seconds':max((r['expired_seconds'] for r in rows),default=None)}

def require_lease_health(snapshot,*,maximum_count=0,maximum_age=0):
    if any(type(v) is not int or v<0 for v in (maximum_count,maximum_age)):raise ValueError('Invalid health budget')
    report=lease_snapshot_report(snapshot)
    if not report['complete'] or report['count']>maximum_count or (report['oldest_seconds'] or 0)>maximum_age:raise RuntimeError('Expired lease health gate failed')
    return report
