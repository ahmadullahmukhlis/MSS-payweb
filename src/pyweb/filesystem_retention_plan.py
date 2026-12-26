from dataclasses import dataclass
from datetime import datetime,timedelta,timezone

@dataclass(frozen=True)
class RetentionPolicy:
    lifetime: timedelta
    def __post_init__(self):
        if not isinstance(self.lifetime,timedelta) or self.lifetime<=timedelta(0): raise ValueError("Invalid retention")
    def deadline(self,created):
        if created.utcoffset() is None: raise ValueError("Timezone required")
        return created.astimezone(timezone.utc)+self.lifetime
    def eligible(self,created,now,*,protected=False):
        if now.utcoffset() is None: raise ValueError("Timezone required")
        return not protected and now.astimezone(timezone.utc)>=self.deadline(created)
    def plan(self,records,now):
        return tuple(key for key,created,protected in records if self.eligible(created,now,protected=protected))

    def remaining(self,created,now):
        if now.utcoffset() is None: raise ValueError("Timezone required")
        return max(timedelta(0),self.deadline(created)-now.astimezone(timezone.utc))

    def as_dict(self):
        return {"lifetime_microseconds":self.lifetime//timedelta(microseconds=1)}

    @classmethod
    def from_dict(cls,row):
        if not isinstance(row,dict) or set(row)!={"lifetime_microseconds"} or type(row["lifetime_microseconds"]) is not int or row["lifetime_microseconds"]<1: raise ValueError("Invalid retention")
        return cls(timedelta(microseconds=row["lifetime_microseconds"]))

    def inventory(self,records,*,maximum=1000):
        from itertools import islice
        if type(maximum) is not int or not 1<=maximum<=100000: raise ValueError("Invalid limit")
        rows=tuple(islice(records,maximum+1))
        if len(rows)>maximum: raise ValueError("Too many records")
        result={}
        for key,created,protected in rows:
            if not isinstance(key,str) or not key or key in result or not isinstance(created,datetime) or created.utcoffset() is None or type(protected) is not bool: raise ValueError("Invalid retention record")
            result[key]=(created,protected)
        return result

    def report(self,records,now):
        rows=self.inventory(records)
        return {key:{"deadline":self.deadline(created),"protected":protected,"eligible":self.eligible(created,now,protected=protected)} for key,(created,protected) in rows.items()}

    def due(self,records,now):
        return tuple(k for k,v in self.report(records,now).items() if v["eligible"])

    def protected(self,records):
        return tuple(k for k,v in self.inventory(records).items() if v[1])

    def next_deadline(self,records,now):
        if now.utcoffset() is None: raise ValueError("Timezone required")
        return min((v["deadline"] for v in self.report(records,now).values() if not v["protected"] and not v["eligible"]),default=None)

    def batch(self,records,now,*,limit=100):
        if type(limit) is not int or not 1<=limit<=1000: raise ValueError("Invalid batch limit")
        report=self.report(records,now)
        return tuple(k for k,v in sorted(report.items(),key=lambda item:item[1]["deadline"]) if v["eligible"])[:limit]

    def confirmed_batch(self,records,now,keys,*,authorize):
        if not isinstance(keys,(tuple,list)) or len(keys)>1000 or len(set(keys))!=len(keys) or not callable(authorize): raise ValueError("Invalid deletion selection")
        eligible=set(self.due(records,now))
        if any(k not in eligible or authorize(k) is not True for k in keys): raise PermissionError("Retention deletion denied")
        return tuple(keys)

def retention_manifest(policy,records,now,*,limit=100):
    rows=policy.inventory(records)
    keys=policy.batch(((k,*v) for k,v in rows.items()),now,limit=limit)
    return tuple({"key":k,"created":rows[k][0].astimezone(timezone.utc).isoformat(),"deadline":policy.deadline(rows[k][0]).isoformat()} for k in keys)

def retention_manifest_digest(manifest):
    import hashlib,json
    if not isinstance(manifest,(list,tuple)) or len(manifest)>1000:raise ValueError("Invalid manifest")
    return hashlib.sha256(json.dumps(manifest,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def retention_manifest_report(manifest):
    return {"count":len(manifest),"keys":tuple(row["key"] for row in manifest),"digest":retention_manifest_digest(manifest)}

def retention_manifest_authorize(manifest,*,actor,authorize):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,row["key"]) is not True for row in manifest):raise PermissionError("Retention denied")
    return manifest

def retention_preview(policy,records,now,*,actor,authorize,limit=100):
    rows=retention_manifest_authorize(retention_manifest(policy,records,now,limit=limit),actor=actor,authorize=authorize)
    return {"manifest":rows,**retention_manifest_report(rows)}

def retention_confirm(policy,records,now,expected,*,actor,authorize,limit=100):
    import hmac
    preview=retention_preview(policy,records,now,actor=actor,authorize=authorize,limit=limit)
    if not isinstance(expected,str) or not expected.isascii() or not hmac.compare_digest(preview["digest"],expected):raise ValueError("Retention plan changed")
    return preview["manifest"]

def retention_manifest_changes(previous,current):
    a={row["key"]:row for row in previous};b={row["key"]:row for row in current}
    return {"added":tuple(k for k in b if k not in a),"removed":tuple(k for k in a if k not in b),"changed":tuple(k for k in a if k in b and a[k]!=b[k])}

def retention_execute_confirmed(policy,records,now,expected,delete_if_unchanged,*,actor,authorize,limit=100):
    from .orm_tools import sync_call
    if not callable(delete_if_unchanged):raise TypeError("Conditional delete callback required")
    rows=retention_confirm(policy,records,now,expected,actor=actor,authorize=authorize,limit=limit)
    # Adapter must atomically check creation time and protection before deletion.
    return {r["key"]:sync_call(delete_if_unchanged,r["key"],datetime.fromisoformat(r["created"])) is True for r in rows}

def retention_execution_report(results):
    if not isinstance(results,dict) or any(type(v) is not bool for v in results.values()):raise ValueError("Invalid result")
    return {"deleted":tuple(k for k,v in results.items() if v),"skipped":tuple(k for k,v in results.items() if not v)}

def retention_require_complete(results):
    report=retention_execution_report(results)
    if report["skipped"]:raise RuntimeError("Retention cleanup incomplete")
    return report
