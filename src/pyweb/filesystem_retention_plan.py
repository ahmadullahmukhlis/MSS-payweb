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
        return not protected and now>=self.deadline(created)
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
