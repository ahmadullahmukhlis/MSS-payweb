"""Bounded job inventory without payloads, lease credentials or error text."""
import re
from sqlalchemy import select
from .queue import Queue,Job
from .orm_tools import sync_call

def job_page(queue,actor,names,authorize,*,state="failed",after=0,limit=50,available_before=None,group_id=None,min_attempts=None,max_attempts=None,available_after=None,standalone_only=False):
    if not isinstance(queue,Queue) or not callable(authorize):raise TypeError("Queue and policy required")
    if not isinstance(names,(tuple,list)) or not 1<=len(names)<=100 or any(not isinstance(n,str) or n not in queue.handlers for n in names) or len(set(names))!=len(names):
        raise ValueError("Invalid job names")
    if state not in ("pending","waiting","running","failed","done","cancelled"):raise ValueError("Invalid state")
    if type(after) is not int or not 0<=after<2**63 or type(limit) is not int or not 1<=limit<=100:raise ValueError("Invalid page")
    if actor is None or any(sync_call(authorize,actor,n) is not True for n in names):raise PermissionError("Inventory denied")
    if available_before is not None and (type(available_before) is not int or not 0<=available_before<2**63):raise ValueError("Invalid availability cutoff")
    if group_id is not None and (not isinstance(group_id,str) or not re.fullmatch(r"[a-f0-9]{32}",group_id)):raise ValueError("Invalid group identity")
    if min_attempts is not None and (type(min_attempts) is not int or not 0<=min_attempts<2**31):raise ValueError("Invalid minimum attempts")
    if type(standalone_only) is not bool or standalone_only and group_id is not None:raise ValueError('Invalid group filter')
    if max_attempts is not None and (type(max_attempts) is not int or not 0<=max_attempts<2**31 or min_attempts is not None and max_attempts<min_attempts):raise ValueError('Invalid maximum attempts')
    if available_after is not None and (type(available_after) is not int or not 0<=available_after<2**63 or available_before is not None and available_after>available_before):raise ValueError('Invalid availability range')
    stmt=select(Job.id,Job.name,Job.state,Job.attempts,Job.available,Job.group_id).where(Job.id>after,Job.name.in_(names),Job.state==state)
    if available_before is not None:stmt=stmt.where(Job.available<=available_before)
    if group_id is not None:stmt=stmt.where(Job.group_id==group_id)
    if min_attempts is not None:stmt=stmt.where(Job.attempts>=min_attempts)
    if max_attempts is not None:stmt=stmt.where(Job.attempts<=max_attempts)
    if available_after is not None:stmt=stmt.where(Job.available>=available_after)
    if standalone_only:stmt=stmt.where(Job.group_id.is_(None))
    stmt=stmt.order_by(Job.id).limit(limit+1)
    with queue.db.transaction() as s:rows=s.execute(stmt).all()
    return {"jobs":[dict(zip(("id","name","state","attempts","available","group_id"),row)) for row in rows[:limit]],
            "next_after":rows[limit-1][0] if len(rows)>limit else None}

def validate_job_page(page):
    if not isinstance(page,dict) or set(page)!={"jobs","next_after"} or not isinstance(page["jobs"],list) or len(page["jobs"])>100: raise ValueError("Invalid page")
    last=0;result=[]
    for row in page["jobs"]:
        if not isinstance(row,dict) or set(row)!={"id","name","state","attempts","available","group_id"} or type(row["id"]) is not int or not last<row["id"]<2**63 or not isinstance(row["name"],str) or not row["name"] or row["state"] not in ("pending","waiting","running","failed","done","cancelled") or type(row["attempts"]) is not int or row["attempts"]<0 or type(row["available"]) is not int or row["available"]<0 or row["group_id"] is not None and (not isinstance(row["group_id"],str) or not re.fullmatch(r"[a-f0-9]{32}",row["group_id"])): raise ValueError("Invalid job metadata")
        last=row["id"];result.append(dict(row))
    cursor=page["next_after"]
    if cursor is not None and (not result or type(cursor) is not int or cursor!=last): raise ValueError("Invalid cursor")
    return {"jobs":result,"next_after":cursor}

def job_page_ids(page):
    return tuple(r["id"] for r in validate_job_page(page)["jobs"])

def job_page_attempts(page):
    rows=validate_job_page(page)["jobs"]
    return {"count":len(rows),"total":sum(r["attempts"] for r in rows),"maximum":max((r["attempts"] for r in rows),default=0)}

def job_page_by_name(page):
    from collections import Counter
    return dict(Counter(r["name"] for r in validate_job_page(page)["jobs"]))

def job_page_group_inventory(page):
    from collections import Counter
    return dict(Counter(r["group_id"] for r in validate_job_page(page)["jobs"] if r["group_id"] is not None))

def job_page_json(page):
    import json
    return json.dumps(validate_job_page(page),ensure_ascii=False,allow_nan=False,separators=(",",":"))

def job_page_csv(page):
    import csv,io
    rows=validate_job_page(page)["jobs"];stream=io.StringIO(newline="")
    writer=csv.writer(stream);keys=("id","name","state","attempts","available","group_id");writer.writerow(keys)
    for r in rows:
        values=[r[k] for k in keys]
        values=["'"+v if isinstance(v,str) and v.startswith(("=","+","-","@","\t","\r")) else v for v in values]
        writer.writerow(values)
    return stream.getvalue()

def iter_job_pages(queue,actor,names,authorize,*,maximum_pages=10,**options):
    if type(maximum_pages) is not int or not 1<=maximum_pages<=100: raise ValueError("Invalid page budget")
    after=options.pop("after",0)
    for _ in range(maximum_pages):
        page=validate_job_page(job_page(queue,actor,names,authorize,after=after,**options))
        if any(row["id"]<=after for row in page["jobs"]): raise RuntimeError("Nonadvancing job page")
        yield page
        after=page["next_after"]
        if after is None: return

def collect_job_inventory(queue,actor,names,authorize,*,maximum_pages=10,**options):
    rows=[];cursor=None
    for page in iter_job_pages(queue,actor,names,authorize,maximum_pages=maximum_pages,**options):
        rows.extend(page["jobs"]);cursor=page["next_after"]
    return {"jobs":rows,"next_after":cursor,"complete":cursor is None}

def job_inventory_summary(inventory):
    from collections import Counter
    if not isinstance(inventory,dict) or set(inventory)!={"jobs","next_after","complete"} or not isinstance(inventory["jobs"],list) or len(inventory["jobs"])>10000 or type(inventory["complete"]) is not bool: raise ValueError("Invalid inventory")
    rows=inventory["jobs"]
    return {"count":len(rows),"states":dict(Counter(r["state"] for r in rows)),"complete":inventory["complete"]}
