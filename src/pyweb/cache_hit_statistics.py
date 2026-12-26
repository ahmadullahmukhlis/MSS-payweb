from dataclasses import dataclass
@dataclass(frozen=True)
class CacheStatistics:
    hits:int=0
    misses:int=0
    def __post_init__(self):
        if any(type(v) is not int or v<0 for v in (self.hits,self.misses)): raise ValueError("Invalid counters")
    @property
    def total(self): return self.hits+self.misses
    @property
    def hit_rate(self): return self.hits/self.total if self.total else None
    def merge(self,other):
        if not isinstance(other,CacheStatistics): raise TypeError("Expected statistics")
        return CacheStatistics(self.hits+other.hits,self.misses+other.misses)

    @property
    def miss_rate(self):
        return self.misses / self.total if self.total else None

    def record(self, *, hit):
        if type(hit) is not bool:
            raise TypeError("Expected boolean cache result")
        return CacheStatistics(self.hits + int(hit), self.misses + int(not hit))

    def record_many(self,results):
        from itertools import islice
        rows=tuple(islice(results,10001))
        if len(rows)>10000 or any(type(v) is not bool for v in rows): raise ValueError('Invalid cache results')
        hits=sum(rows)
        return self.merge(CacheStatistics(hits,len(rows)-hits))

    @classmethod
    def combine(cls,statistics):
        from itertools import islice
        rows=tuple(islice(statistics,10001))
        if len(rows)>10000 or any(not isinstance(v,cls) for v in rows): raise ValueError('Invalid statistics')
        return cls(sum(v.hits for v in rows),sum(v.misses for v in rows))

    def delta(self,previous):
        if not isinstance(previous,CacheStatistics) or self.hits<previous.hits or self.misses<previous.misses: raise ValueError('Counters moved backward')
        return CacheStatistics(self.hits-previous.hits,self.misses-previous.misses)

    def hit_percent(self):
        return None if self.hit_rate is None else self.hit_rate*100

    def miss_percent(self):
        return None if self.miss_rate is None else self.miss_rate*100

    def meets_target(self,minimum,*,min_samples=1):
        import math
        if type(minimum) not in (int,float) or not math.isfinite(minimum) or not 0<=minimum<=1 or type(min_samples) is not int or min_samples<1: raise ValueError('Invalid target')
        return self.total>=min_samples and self.hit_rate>=minimum

    def additional_hits(self,minimum):
        from fractions import Fraction
        if type(minimum) not in (int,float) or not 0<=minimum<1: raise ValueError('Invalid target')
        p=Fraction(str(minimum));need=(p*self.total-self.hits)/(1-p)
        return max(0,-(-need.numerator//need.denominator))

    def as_dict(self):
        return {'hits':self.hits,'misses':self.misses,'total':self.total,'hit_rate':self.hit_rate}

    @classmethod
    def from_dict(cls,values):
        if not isinstance(values,dict) or set(values)!={'hits','misses'}: raise ValueError('Invalid counter document')
        return cls(**values)

    def compare(self,other):
        if not isinstance(other,CacheStatistics) or not self.total or not other.total: raise ValueError('Nonempty samples required')
        a=self.hits*other.total;b=other.hits*self.total
        return (a>b)-(a<b)


def statistics_inventory(rows):
    if not isinstance(rows,dict) or len(rows)>1000 or any(not isinstance(k,str) or not k or not isinstance(v,CacheStatistics) for k,v in rows.items()): raise ValueError('Invalid statistics inventory')
    return dict(rows)


def statistics_global(rows):
    return CacheStatistics.combine(statistics_inventory(rows).values())


def statistics_rates(rows):
    return {k:v.hit_rate for k,v in statistics_inventory(rows).items()}


def statistics_below_target(rows,target,*,min_samples=1):
    CacheStatistics().meets_target(target,min_samples=min_samples)
    return tuple(k for k,v in statistics_inventory(rows).items() if v.total>=min_samples and not v.meets_target(target,min_samples=min_samples))


def statistics_low_samples(rows,minimum):
    if type(minimum) is not int or minimum<1: raise ValueError('Invalid minimum')
    return tuple(k for k,v in statistics_inventory(rows).items() if v.total<minimum)


def statistics_rank(rows,*,min_samples=1):
    if type(min_samples) is not int or min_samples<1: raise ValueError('Invalid minimum')
    return tuple(k for k,v in sorted(statistics_inventory(rows).items(),key=lambda item:(-item[1].hit_rate if item[1].total else 0,item[0])) if v.total>=min_samples)


def statistics_fleet_delta(previous,current):
    a,b=map(statistics_inventory,(previous,current))
    if not a.keys()<=b.keys(): raise ValueError('Missing counters')
    return {k:v.delta(a.get(k,CacheStatistics())) for k,v in b.items()}


def statistics_documents(rows):
    return {k:{'hits':v.hits,'misses':v.misses} for k,v in statistics_inventory(rows).items()}


def statistics_from_documents(rows):
    if not isinstance(rows,dict) or len(rows)>1000: raise ValueError('Invalid documents')
    return statistics_inventory({k:CacheStatistics.from_dict(v) for k,v in rows.items()})


def statistics_slo_report(rows,target,*,min_samples=1):
    rows=statistics_inventory(rows)
    return {'global':statistics_global(rows).as_dict(),'below_target':statistics_below_target(rows,target,min_samples=min_samples),'insufficient':statistics_low_samples(rows,min_samples)}

def statistics_exact_rate(statistics):
    if not isinstance(statistics,CacheStatistics): raise TypeError('Expected statistics')
    from fractions import Fraction
    return Fraction(statistics.hits,statistics.total) if statistics.total else None

def statistics_window(previous,current):
    return statistics_fleet_delta(previous,current)

def statistics_miss_budget(statistics,target):
    from fractions import Fraction
    if not isinstance(statistics,CacheStatistics) or type(target) not in (int,float) or not 0<=target<=1: raise ValueError('Invalid target')
    p=Fraction(str(target))
    return statistics.total*(1-p)-statistics.misses

def statistics_window_report(previous,current,target,*,min_samples=1):
    rows=statistics_window(previous,current)
    return {**statistics_slo_report(rows,target,min_samples=min_samples),'samples':{k:v.total for k,v in rows.items()}}

def statistics_require_target(rows,target,*,min_samples=1):
    report=statistics_slo_report(rows,target,min_samples=min_samples)
    if report['below_target'] or report['insufficient']: raise RuntimeError('Cache SLO failed')
    return report

def statistics_target_transitions(before,after,target,*,min_samples=1):
    a,b=map(statistics_inventory,(before,after));CacheStatistics().meets_target(target,min_samples=min_samples)
    common=a.keys()&b.keys()
    return {'regressed':tuple(sorted(k for k in common if a[k].meets_target(target,min_samples=min_samples) and not b[k].meets_target(target,min_samples=min_samples))),'recovered':tuple(sorted(k for k in common if not a[k].meets_target(target,min_samples=min_samples) and b[k].meets_target(target,min_samples=min_samples)))}

def statistics_miss_contributors(rows):
    rows=statistics_inventory(rows);total=sum(v.misses for v in rows.values())
    from fractions import Fraction
    return {k:Fraction(v.misses,total) if total else None for k,v in rows.items()}

def statistics_merge_fleets(*inventories):
    if not 1<=len(inventories)<=32: raise ValueError('Invalid fleets')
    result={}
    for fleet in inventories:
        for k,v in statistics_inventory(fleet).items(): result[k]=result.get(k,CacheStatistics()).merge(v)
    return statistics_inventory(result)

def statistics_error_budget_report(rows,target):
    return {k:statistics_miss_budget(v,target) for k,v in statistics_inventory(rows).items()}

def statistics_window_require_target(previous,current,target,*,min_samples=1):
    return statistics_require_target(statistics_window(previous,current),target,min_samples=min_samples)


def observation_timestamp(value):
    from math import isfinite
    if type(value) not in (int,float) or not isfinite(value):raise ValueError("Invalid timestamp")
    return value

def observation_inventory(rows):
    from itertools import islice
    rows=tuple(islice(rows,10001))
    if len(rows)>10000:raise ValueError("Observation budget exceeded")
    for stamp,stats in rows:
        observation_timestamp(stamp)
        if not isinstance(stats,CacheStatistics):raise ValueError("Invalid counters")
    if any(a[0]>=b[0] for a,b in zip(rows,rows[1:])):raise ValueError("Unordered observations")
    return rows

def observation_intervals(rows):
    rows=observation_inventory(rows)
    return tuple((a[0],b[0],b[1].delta(a[1])) for a,b in zip(rows,rows[1:]))

def observation_window(rows,start,end):
    observation_timestamp(start);observation_timestamp(end)
    if start>=end:raise ValueError("Invalid window")
    return tuple(r for r in observation_intervals(rows) if start<=r[0] and r[1]<=end)

def observation_window_stats(rows,start,end):
    return CacheStatistics.combine(r[2] for r in observation_window(rows,start,end))

def observation_throughput(rows,start,end):
    stats=observation_window_stats(rows,start,end)
    return stats.total/(end-start)

def observation_slo(rows,start,end,target,*,min_samples=1):
    stats=observation_window_stats(rows,start,end)
    return {"ready":stats.meets_target(target,min_samples=min_samples),"statistics":stats.as_dict()}

def observation_regressions(rows,target):
    CacheStatistics().meets_target(target)
    return tuple((a,b) for a,b,s in observation_intervals(rows) if s.total and not s.meets_target(target))

def observation_peak_interval(rows):
    return max(observation_intervals(rows),key=lambda r:r[2].total/(r[1]-r[0]),default=None)

def observation_documents(rows):
    return tuple({"start":a,"end":b,**s.as_dict()} for a,b,s in observation_intervals(rows))


def observation_reset_report(rows):
    """Separate valid counter intervals from resets; never infer missing activity."""
    inventory=observation_inventory(rows)
    intervals=[]
    resets=[]
    for (start,before),(end,after) in zip(inventory,inventory[1:]):
        if after.hits<before.hits or after.misses<before.misses:
            resets.append({"start":start,"end":end,"hits_reset":after.hits<before.hits,
                           "misses_reset":after.misses<before.misses})
        else:
            intervals.append({"start":start,"end":end,**after.delta(before).as_dict()})
    stats=CacheStatistics(sum(row["hits"] for row in intervals),
                          sum(row["misses"] for row in intervals))
    return {"intervals":intervals,"resets":resets,"observed":stats.as_dict(),
            "complete":not resets}
