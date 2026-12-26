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

class HeartbeatRegistry:
    """Process-local registry; use an external backend for distributed workers."""
    def __init__(self,*,maximum=1000):
        from threading import RLock
        if type(maximum) is not int or not 1<=maximum<=1000:raise ValueError("Invalid worker capacity")
        self._maximum=maximum;self._rows={};self._lock=RLock()

    def register(self,heartbeat):
        heartbeat=heartbeat_from_document(heartbeat_document(heartbeat))
        with self._lock:
            prior=self._rows.get(heartbeat.worker_id)
            if prior is not None and heartbeat.last_seen<prior.last_seen:raise ValueError("Heartbeat moved backward")
            if prior is None and len(self._rows)>=self._maximum:raise OverflowError("Worker capacity exceeded")
            self._rows[heartbeat.worker_id]=heartbeat
        return heartbeat

    def renew_worker(self,worker_id,now):
        with self._lock:
            row=self._rows[worker_id]
            return self.register(row.renew(now))

    def get_worker(self,worker_id):
        with self._lock:return self._rows.get(worker_id)

    def unregister(self,worker_id,*,expected_last_seen):
        with self._lock:
            row=self._rows.get(worker_id)
            if row is None or row.last_seen!=expected_last_seen:return False
            del self._rows[worker_id];return True

    def snapshot(self):
        with self._lock:return tuple(self._rows.values())

    def report(self,now):
        return heartbeat_fleet_report(self.snapshot(),now)

    def prune(self,now):
        with self._lock:
            keys=heartbeat_expired(self._rows.values(),now)
            for key in keys:del self._rows[key]
            return keys

    def export(self):
        return tuple(heartbeat_document(row) for row in self.snapshot())

    def restore(self,documents):
        from itertools import islice
        rows=tuple(islice(documents,self._maximum+1))
        if len(rows)>self._maximum:raise OverflowError("Worker capacity exceeded")
        inventory=heartbeat_inventory(heartbeat_from_document(row) for row in rows)
        with self._lock:
            for key,row in inventory.items():
                if key in self._rows and row.last_seen<self._rows[key].last_seen:raise ValueError("Heartbeat moved backward")
            merged={**self._rows,**inventory}
            if len(merged)>self._maximum:raise OverflowError("Worker capacity exceeded")
            self._rows=merged
        return len(inventory)

    def require_alive(self,now,required):
        return heartbeat_require_alive(self.snapshot(),now,required)

def heartbeat_freshness_policy(*,maximum_age,maximum_future_skew=timedelta(0)):
    if any(not isinstance(v,timedelta) or v<timedelta(0) for v in (maximum_age,maximum_future_skew)):raise ValueError('Invalid freshness policy')
    return {'maximum_age':maximum_age,'maximum_future_skew':maximum_future_skew}

def heartbeat_freshness_state(heartbeat,now,policy):
    p=heartbeat_freshness_policy(**policy);heartbeat.age(now)
    if heartbeat.last_seen.astimezone(timezone.utc)-now.astimezone(timezone.utc)>p['maximum_future_skew']:return 'future'
    if not heartbeat.is_alive(now):return 'expired'
    return 'stale' if heartbeat.age(now)>p['maximum_age'] else 'fresh'

def heartbeat_freshness_inventory(heartbeats,now,policy):
    return {k:heartbeat_freshness_state(v,now,policy) for k,v in heartbeat_inventory(heartbeats).items()}

def heartbeat_freshness_counts(heartbeats,now,policy):
    from collections import Counter
    return dict(Counter(heartbeat_freshness_inventory(heartbeats,now,policy).values()))

def heartbeat_quorum_report(heartbeats,now,policy,*,minimum,required=()):
    if type(minimum) is not int or minimum<1 or not isinstance(required,(list,tuple)):raise ValueError('Invalid quorum')
    states=heartbeat_freshness_inventory(heartbeats,now,policy);fresh=tuple(k for k,v in states.items() if v=='fresh')
    return {'ready':len(fresh)>=minimum and set(required)<=set(fresh),'fresh':fresh,'states':states,'deficit':max(0,minimum-len(fresh))}

def heartbeat_quorum_require(heartbeats,now,policy,**options):
    report=heartbeat_quorum_report(heartbeats,now,policy,**options)
    if not report['ready']:raise RuntimeError('Worker quorum unavailable')
    return report

def heartbeat_freshness_changes(previous,current,now,policy):
    a,b=(heartbeat_freshness_inventory(v,now,policy) for v in (previous,current))
    return {'added':tuple(sorted(b.keys()-a.keys())),'removed':tuple(sorted(a.keys()-b.keys())),'changed':tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}

def heartbeat_snapshot_digest(heartbeats):
    import hashlib,json
    rows=heartbeat_inventory(heartbeats)
    return hashlib.sha256(json.dumps([heartbeat_document(rows[k]) for k in sorted(rows)],sort_keys=True).encode()).hexdigest()

def heartbeat_snapshot_verify(heartbeats,digest):
    import hmac
    rows=heartbeat_inventory(heartbeats)
    if not isinstance(digest,str) or not hmac.compare_digest(heartbeat_snapshot_digest(rows.values()),digest):raise ValueError('Snapshot mismatch')
    return rows

def heartbeat_registry_quorum(registry,now,policy,**options):
    if not isinstance(registry,HeartbeatRegistry):raise TypeError('Expected registry')
    return heartbeat_quorum_report(registry.snapshot(),now,policy,**options)


def heartbeat_refresh_plan(heartbeats,now,*,lead,limit=100):
    """Plan refreshes ordered by absolute expiration without changing heartbeats."""
    if not isinstance(now,datetime) or now.utcoffset() is None:
        raise ValueError("Aware clock required")
    if not isinstance(lead,timedelta) or lead<timedelta(0) or type(limit) is not int or not 1<=limit<=1000:
        raise ValueError("Invalid refresh budget")
    rows=heartbeat_inventory(heartbeats)
    now=now.astimezone(timezone.utc)
    due=[v for v in rows.values() if v.expires_at()-now<=lead]
    due.sort(key=lambda v:(v.expires_at(),v.worker_id))
    return {"selected":tuple(v.worker_id for v in due[:limit]),"due":len(due),
            "deferred":max(0,len(due)-limit),"expired":tuple(v.worker_id for v in due if not v.is_alive(now))}
