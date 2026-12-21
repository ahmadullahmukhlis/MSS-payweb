from dataclasses import dataclass
from datetime import datetime,timedelta,timezone
@dataclass(frozen=True)
class WorkerHeartbeat:
    worker_id: str
    last_seen: datetime
    ttl: timedelta
    def __post_init__(self):
        if not isinstance(self.worker_id,str) or not self.worker_id or self.last_seen.utcoffset() is None or self.ttl<=timedelta(0):
            raise ValueError("Invalid heartbeat")
    def age(self,now):
        if now.utcoffset() is None: raise ValueError("Timezone required")
        return max(timedelta(0),now.astimezone(timezone.utc)-self.last_seen.astimezone(timezone.utc))
    def is_alive(self,now):
        return self.age(now)<self.ttl
    def expires_at(self):
        return self.last_seen.astimezone(timezone.utc)+self.ttl


    def renew(self,now):
        if not isinstance(now,datetime) or now.utcoffset() is None or now.astimezone(timezone.utc)<self.last_seen.astimezone(timezone.utc):raise ValueError("Invalid renewal instant")
        return WorkerHeartbeat(self.worker_id,now,self.ttl)


def heartbeat_document(heartbeat):
    if not isinstance(heartbeat,WorkerHeartbeat): raise TypeError('Expected heartbeat')
    return {'worker_id':heartbeat.worker_id,'last_seen':heartbeat.last_seen.astimezone(timezone.utc).isoformat(),'ttl_us':heartbeat.ttl//timedelta(microseconds=1)}


def heartbeat_from_document(row):
    if not isinstance(row,dict) or set(row)!={'worker_id','last_seen','ttl_us'} or not isinstance(row['last_seen'],str) or len(row['last_seen'])>64 or type(row['ttl_us']) is not int or not 1<=row['ttl_us']<=86400000000: raise ValueError('Invalid heartbeat document')
    return WorkerHeartbeat(row['worker_id'],datetime.fromisoformat(row['last_seen']),timedelta(microseconds=row['ttl_us']))


def heartbeat_remaining(heartbeat,now):
    heartbeat.age(now)
    return max(timedelta(0),heartbeat.expires_at()-now.astimezone(timezone.utc))


def heartbeat_inventory(heartbeats):
    from itertools import islice
    rows=tuple(islice(heartbeats,1001));result={}
    if len(rows)>1000: raise ValueError('Heartbeat budget exceeded')
    for row in rows:
        if not isinstance(row,WorkerHeartbeat) or row.worker_id in result: raise ValueError('Invalid heartbeat inventory')
        result[row.worker_id]=row
    return result


def heartbeat_fleet_status(heartbeats,now):
    return {k:v.is_alive(now) for k,v in heartbeat_inventory(heartbeats).items()}


def heartbeat_expired(heartbeats,now):
    return tuple(k for k,v in heartbeat_fleet_status(heartbeats,now).items() if not v)


def heartbeat_next_expiration(heartbeats,now):
    return min((v.expires_at() for v in heartbeat_inventory(heartbeats).values() if v.is_alive(now)),default=None)


def heartbeat_merge(previous,current):
    a,b=map(heartbeat_inventory,(previous,current));result=dict(a)
    for key,row in b.items():
        if key in a and row.last_seen.astimezone(timezone.utc)<a[key].last_seen.astimezone(timezone.utc): raise ValueError('Heartbeat moved backward')
        result[key]=row
    return tuple(result.values())


def heartbeat_require_alive(heartbeats,now,required):
    rows=heartbeat_fleet_status(heartbeats,now)
    if not isinstance(required,(list,tuple)) or len(required)>1000 or any(rows.get(k) is not True for k in required): raise RuntimeError('Required worker unavailable')
    return tuple(required)


def heartbeat_fleet_report(heartbeats,now):
    rows=heartbeat_inventory(heartbeats);alive=tuple(k for k,v in rows.items() if v.is_alive(now))
    return {'workers':len(rows),'alive':alive,'expired':tuple(k for k in rows if k not in alive),'next_expiration':heartbeat_next_expiration(rows.values(),now)}
