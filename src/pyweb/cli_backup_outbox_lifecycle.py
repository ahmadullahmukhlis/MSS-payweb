"""Explicit lifecycle operations for the local notification outbox."""
import time
from .cli_backup_outbox import connection

STATES=("pending","failed","delivered","dead_letter","cancelled")

def queue_status(directory):
    with connection(directory) as db:
        counts={state:0 for state in STATES}
        for row in db.execute("SELECT status,count(*) AS total FROM notifications GROUP BY status"):
            counts[row["status"]]=row["total"]
        return [{"status":state,"count":count} for state,count in counts.items()]

def dead_letters(directory,*,limit=100,max_runs=5):
    if type(limit) is not int or not 1<=limit<=1000:raise ValueError("Limit must be 1 to 1000")
    if type(max_runs) is not int or not 1<=max_runs<=20:raise ValueError("Max runs must be 1 to 20")
    with connection(directory) as db:
        return [dict(row) for row in db.execute("""SELECT id,channel,status,runs,created,updated FROM notifications
            WHERE status='dead_letter' OR (status='failed' AND runs>=?) ORDER BY id DESC LIMIT ?""",(max_runs,limit))]

def transition(directory,identifier,action,*,confirmed=False):
    if not confirmed:raise ValueError("Notification lifecycle changes require --yes")
    if type(identifier) is not int or identifier<1:raise ValueError("Invalid notification ID")
    allowed={"cancel":("pending","failed","dead_letter"),"requeue":("failed","dead_letter","cancelled")}
    if action not in allowed:raise ValueError("Unsupported lifecycle action")
    with connection(directory) as db:
        with db:
            db.execute("BEGIN IMMEDIATE")
            row=db.execute("SELECT * FROM notifications WHERE id=?",(identifier,)).fetchone()
            if row is None or row["status"] not in allowed[action]:
                raise ValueError("Notification does not exist or cannot transition")
            status="cancelled"
            runs=row["runs"]
            if action=="requeue":
                duplicate=db.execute("""SELECT id FROM notifications WHERE id<>? AND fingerprint=? AND channel=?
                    AND status IN ('pending','failed','dead_letter') LIMIT 1""",(identifier,row["fingerprint"],row["channel"])).fetchone()
                if duplicate:raise ValueError("Another unresolved notification has the same fingerprint")
                status="pending"
                runs=0
            db.execute("UPDATE notifications SET status=?,runs=?,updated=? WHERE id=?",(status,runs,int(time.time()),identifier))
            return [{"id":identifier,"channel":row["channel"],"status":status,"runs":runs}]

def maintenance_preview(directory,*,days=30,limit=100,now=None):
    if type(days) is not int or not 1<=days<=36500:raise ValueError("Retention days must be 1 to 36500")
    if type(limit) is not int or not 1<=limit<=1000:raise ValueError("Limit must be 1 to 1000")
    cutoff=int(time.time() if now is None else now)-days*86400
    with connection(directory) as db:
        return [dict(row) for row in db.execute("""SELECT id,channel,status,runs,created,updated FROM notifications
            WHERE status IN ('delivered','cancelled') AND updated<? ORDER BY updated,id LIMIT ?""",(cutoff,limit))]

import hashlib
import json
from itertools import islice

def lifecycle_selection(ids,*,maximum=100):
    if isinstance(ids,(str,bytes)) or type(maximum) is not int or not 1<=maximum<=1000: raise ValueError("Invalid selection")
    rows=tuple(islice(ids,maximum+1))
    if not 1<=len(rows)<=maximum or any(type(i) is not int or not 1<=i<2**63 for i in rows) or len(set(rows))!=len(rows): raise ValueError("Invalid selection")
    return tuple(sorted(rows))

def lifecycle_states(states):
    if not isinstance(states,(list,tuple)) or not states or len(states)>len(STATES) or any(s not in STATES for s in states) or len(set(states))!=len(states): raise ValueError("Invalid states")
    return tuple(states)

def lifecycle_inventory(directory,ids,*,maximum=100):
    ids=lifecycle_selection(ids,maximum=maximum)
    marks=",".join("?" for _ in ids)
    with connection(directory) as db:
        rows=db.execute(f"SELECT id,channel,status,runs,created,updated FROM notifications WHERE id IN ({marks}) ORDER BY id",ids).fetchall()
    if len(rows)!=len(ids): raise LookupError("Notification selection unavailable")
    return tuple(dict(row) for row in rows)

def lifecycle_report(directory,ids,**options):
    rows=lifecycle_inventory(directory,ids,**options)
    return {"count":len(rows),"states":{s:sum(r["status"]==s for r in rows) for s in STATES},"items":rows}

def retention_review(directory,*,days=30,limit=100,now=None):
    stamp=int(time.time()) if now is None else now
    if type(stamp) is not int or not 0<=stamp<2**63: raise ValueError("Invalid time")
    rows=maintenance_preview(directory,days=days,limit=limit,now=stamp)
    return {"cutoff":stamp-days*86400,"items":rows,"digest":retention_digest(rows,stamp-days*86400)}

def retention_digest(rows,cutoff):
    if type(cutoff) is not int or not -2**63<=cutoff<2**63 or not isinstance(rows,(list,tuple)) or len(rows)>1000: raise ValueError("Invalid retention plan")
    fields=("id","channel","status","runs","created","updated")
    normalized=[]
    for row in rows:
        if not isinstance(row,dict) or set(row)!=set(fields) or row["status"] not in ("delivered","cancelled") or type(row["updated"]) is not int or row["updated"]>=cutoff: raise ValueError("Invalid retention item")
        normalized.append({k:row[k] for k in fields})
    if normalized: lifecycle_selection([r["id"] for r in normalized],maximum=1000)
    return hashlib.sha256(json.dumps({"cutoff":cutoff,"items":sorted(normalized,key=lambda r:r["id"])},sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()

def retention_execute(directory,plan,*,confirmed=False):
    import hmac
    if confirmed is not True: raise PermissionError("Confirmation required")
    if not isinstance(plan,dict) or set(plan)!={"cutoff","items","digest"} or not isinstance(plan["digest"],str) or not plan["digest"].isascii() or not hmac.compare_digest(retention_digest(plan["items"],plan["cutoff"]),plan["digest"]): raise ValueError("Invalid retention plan")
    with connection(directory) as db:
        with db:
            db.execute("BEGIN IMMEDIATE")
            for row in plan["items"]:
                deleted=db.execute("DELETE FROM notifications WHERE id=? AND channel=? AND status=? AND runs=? AND created=? AND updated=? AND updated<?",(row["id"],row["channel"],row["status"],row["runs"],row["created"],row["updated"],plan["cutoff"])).rowcount
                if deleted!=1: raise RuntimeError("Retention inventory changed")
    return len(plan["items"])

def lifecycle_cancel_batch(directory,expected,*,confirmed=False,now=None):
    if confirmed is not True: raise PermissionError("Confirmation required")
    if not isinstance(expected,dict): raise ValueError("Expected state mapping")
    ids=lifecycle_selection(list(expected))
    if any(expected[i] not in ("pending","failed","dead_letter") for i in ids): raise ValueError("Invalid cancel state")
    stamp=int(time.time()) if now is None else now
    if type(stamp) is not int or not 0<=stamp<2**63: raise ValueError("Invalid time")
    with connection(directory) as db:
        with db:
            db.execute("BEGIN IMMEDIATE")
            for i in ids:
                if db.execute("UPDATE notifications SET status='cancelled',updated=? WHERE id=? AND status=?",(stamp,i,expected[i])).rowcount!=1: raise RuntimeError("Notification state changed")
    return len(ids)

def lifecycle_page(directory,*,states=STATES,after=0,limit=100):
    states=lifecycle_states(states)
    if type(after) is not int or not 0<=after<2**63 or type(limit) is not int or not 1<=limit<=1000: raise ValueError("Invalid page")
    marks=",".join("?" for _ in states)
    with connection(directory) as db:
        rows=[dict(r) for r in db.execute(f"SELECT id,channel,status,runs,created,updated FROM notifications WHERE status IN ({marks}) AND id>? ORDER BY id LIMIT ?",(*states,after,limit+1))]
    return {"items":rows[:limit],"next_after":rows[limit-1]["id"] if len(rows)>limit else None}

def lifecycle_age_report(directory,*,now=None):
    stamp=int(time.time()) if now is None else now
    if type(stamp) is not int or stamp<0: raise ValueError("Invalid time")
    with connection(directory) as db:
        rows=db.execute("SELECT status,count(*) AS count,min(created) AS oldest FROM notifications GROUP BY status").fetchall()
    return {r["status"]:{"count":r["count"],"oldest_age":max(0,stamp-r["oldest"])} for r in rows if r["status"] in STATES}
