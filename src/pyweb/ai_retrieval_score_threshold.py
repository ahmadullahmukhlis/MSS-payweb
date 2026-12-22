import math
class ThresholdIndex:
    def __init__(self,index,*,threshold=0.5):
        if type(threshold) not in (int,float) or not math.isfinite(threshold) or not -1<=threshold<=1:raise ValueError("Invalid cosine threshold")
        self.index,self.threshold=index,threshold
    def put(self,*args,**kwargs):return self.index.put(*args,**kwargs)
    def search(self,vector,limit=5):
        if type(limit) is not int or not 1<=limit<=100:raise ValueError("Invalid limit")
        hits=self.index.search(vector,limit)
        return [h for h in hits if math.isfinite(h["score"]) and h["score"]>=self.threshold]

def validate_threshold(value):
    if type(value) not in (int,float) or not math.isfinite(value) or not -1<=value<=1:raise ValueError("Invalid score")
    return value

def validate_hit(hit):
    if not isinstance(hit,dict) or not isinstance(hit.get("id"),str) or not 1<=len(hit["id"])<=512 or not isinstance(hit.get("text"),str):raise ValueError("Invalid hit")
    validate_threshold(hit.get("score"))
    return dict(hit)

def checked_hits(hits,*,limit=100):
    from itertools import islice
    if type(limit) is not int or not 1<=limit<=100:raise ValueError("Invalid hit limit")
    rows=tuple(islice(hits,limit+1))
    if len(rows)>limit:raise ValueError("Too many hits")
    rows=tuple(validate_hit(h) for h in rows)
    if len({h["id"] for h in rows})!=len(rows):raise ValueError("Duplicate hit")
    return rows

def filter_hits(hits,threshold,*,limit=100):
    validate_threshold(threshold)
    return tuple(h for h in checked_hits(hits,limit=limit) if h["score"]>=threshold)

def rank_hits(hits,*,limit=100):
    return tuple(sorted(checked_hits(hits,limit=limit),key=lambda h:(-h["score"],h["id"])))

def score_report(hits,threshold,*,limit=100):
    rows=checked_hits(hits,limit=limit);accepted=filter_hits(rows,threshold,limit=limit)
    return {"count":len(rows),"accepted":len(accepted),"rejected":len(rows)-len(accepted),"best":max((h["score"] for h in rows),default=None)}

def require_evidence(hits,threshold,*,limit=100):
    rows=filter_hits(hits,threshold,limit=limit)
    if not rows:raise LookupError("No qualifying evidence")
    return rows

def search_checked(index,vector,*,threshold=.5,limit=5):
    validate_threshold(threshold)
    if type(limit) is not int or not 1<=limit<=100:raise ValueError("Invalid limit")
    return rank_hits(filter_hits(index.search(vector,limit),threshold,limit=limit),limit=limit)

def search_authorized(index,vector,*,actor,authorize,threshold=.5,limit=5):
    if actor is None or not callable(authorize):raise PermissionError("Search denied")
    rows=search_checked(index,vector,threshold=threshold,limit=limit)
    return tuple(h for h in rows if authorize(actor,h["id"]) is True)

class StrictThresholdIndex(ThresholdIndex):
    def search(self,vector,limit=5):
        return list(search_checked(self.index,vector,threshold=self.threshold,limit=limit))


def score_band(hits,minimum,maximum,*,limit=100):
    validate_threshold(minimum);validate_threshold(maximum)
    if minimum>maximum:raise ValueError('Reversed score bounds')
    return tuple(v for v in checked_hits(hits,limit=limit) if minimum<=v['score']<=maximum)


def score_margin(hits,*,limit=100):
    rows=rank_hits(hits,limit=limit)
    return rows[0]['score']-rows[1]['score'] if len(rows)>=2 else None


def score_gap_filter(hits,*,gap,limit=100):
    if type(gap) not in (int,float) or not math.isfinite(gap) or not 0<=gap<=2:raise ValueError('Invalid score gap')
    rows=rank_hits(hits,limit=limit)
    return tuple(v for v in rows if rows[0]['score']-v['score']<=gap)


def score_threshold_plan(hits,threshold,*,minimum=1,limit=100):
    if type(minimum) is not int or not 1<=minimum<=100:raise ValueError('Invalid evidence count')
    rows=filter_hits(hits,threshold,limit=limit)
    return {'eligible':len(rows),'ready':len(rows)>=minimum,'selected':rows}


def score_threshold_require(hits,threshold,*,minimum=1,limit=100):
    row=score_threshold_plan(hits,threshold,minimum=minimum,limit=limit)
    if not row['ready']:raise LookupError('Insufficient evidence')
    return row['selected']


def score_histogram(hits,boundaries,*,limit=100):
    from bisect import bisect_left
    if not isinstance(boundaries,(list,tuple)) or not 1<=len(boundaries)<=100:raise ValueError('Invalid boundaries')
    for v in boundaries:validate_threshold(v)
    if any(a>=b for a,b in zip(boundaries,boundaries[1:])):raise ValueError('Unordered boundaries')
    counts=[0]*(len(boundaries)+1)
    for row in checked_hits(hits,limit=limit):counts[bisect_left(boundaries,row['score'])]+=1
    return tuple(counts)


def score_rank_authorized(hits,*,actor,authorize,threshold=-1,limit=100):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize):raise PermissionError('Search denied')
    rows=filter_hits(hits,threshold,limit=limit)
    return rank_hits([v for v in rows if sync_call(authorize,actor,v['id']) is True],limit=limit)


def score_context_budget(hits,*,threshold=-1,max_bytes=32768,limit=100):
    if type(max_bytes) is not int or not 1<=max_bytes<=1048576:raise ValueError('Invalid context budget')
    rows=rank_hits(filter_hits(hits,threshold,limit=limit),limit=limit);result=[];used=0
    for row in rows:
        size=len(row['text'].encode())
        if used+size>max_bytes:break
        result.append(row);used+=size
    return tuple(result)


def score_selection_delta(before,after,*,limit=100):
    a,b=({v['id']:v['score'] for v in checked_hits(rows,limit=limit)} for rows in (before,after))
    return {'added':tuple(sorted(b.keys()-a.keys())),'removed':tuple(sorted(a.keys()-b.keys())),'changed':tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}


def score_search_context(index,vector,*,actor,authorize,threshold=.5,limit=5,max_bytes=32768):
    rows=score_rank_authorized(index.search(vector,limit),actor=actor,authorize=authorize,threshold=threshold,limit=limit)
    return score_context_budget(rows,threshold=threshold,max_bytes=max_bytes,limit=limit)

def score_values(hits,*,limit=100):
    return tuple(r['score'] for r in checked_hits(hits,limit=limit))

def score_minimum(hits,**options):
    return min(score_values(hits,**options),default=None)

def score_maximum(hits,**options):
    return max(score_values(hits,**options),default=None)

def score_mean(hits,**options):
    values=score_values(hits,**options)
    return math.fsum(values)/len(values) if values else None

def score_median(hits,**options):
    from statistics import median
    values=score_values(hits,**options)
    return median(values) if values else None

def score_rejected_ids(hits,threshold,*,limit=100):
    validate_threshold(threshold)
    return tuple(r['id'] for r in checked_hits(hits,limit=limit) if r['score']<threshold)

def score_accepted_ids(hits,threshold,**options):
    return tuple(r['id'] for r in filter_hits(hits,threshold,**options))

def score_acceptance_ratio(hits,threshold,*,limit=100):
    from fractions import Fraction
    rows=checked_hits(hits,limit=limit);accepted=filter_hits(rows,threshold,limit=limit)
    return Fraction(len(accepted),len(rows)) if rows else None

def score_require_margin(hits,minimum,*,limit=100):
    if type(minimum) not in (int,float) or not math.isfinite(minimum) or not 0<=minimum<=2: raise ValueError('Invalid margin')
    value=score_margin(hits,limit=limit)
    if value is None or value<minimum: raise LookupError('Score margin too small')
    return value

def score_distribution_report(hits,threshold,*,limit=100):
    rows=checked_hits(hits,limit=limit)
    return {**score_report(rows,threshold,limit=limit),'minimum':score_minimum(rows),'mean':score_mean(rows),'median':score_median(rows)}

def labeled_hit_inventory(hits,labels):
    rows=checked_hits(hits)
    if not isinstance(labels,dict) or labels.keys()!={r["id"] for r in rows} or any(type(v) is not bool for v in labels.values()):raise ValueError("Invalid labels")
    return tuple((r["score"],labels[r["id"]]) for r in rows)

def threshold_confusion(hits,labels,threshold):
    validate_threshold(threshold);counts=dict.fromkeys(("tp","fp","tn","fn"),0)
    for score,relevant in labeled_hit_inventory(hits,labels):
        counts["tp" if relevant and score>=threshold else "fn" if relevant else "fp" if score>=threshold else "tn"]+=1
    return counts

def threshold_metrics(counts):
    if set(counts)!={"tp","fp","tn","fn"} or any(type(v) is not int or v<0 for v in counts.values()):raise ValueError("Invalid confusion matrix")
    tp,fp,tn,fn=(counts[k] for k in ("tp","fp","tn","fn"))
    return {"precision":tp/(tp+fp) if tp+fp else 0.0,"recall":tp/(tp+fn) if tp+fn else 0.0,"f1":2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else 0.0,"accuracy":(tp+tn)/(tp+fp+tn+fn) if tp+fp+tn+fn else 0.0}

def threshold_evaluation(hits,labels,threshold):
    counts=threshold_confusion(hits,labels,threshold)
    return {"threshold":threshold,"counts":counts,**threshold_metrics(counts)}

def threshold_candidates(hits):
    rows=checked_hits(hits)
    return tuple(sorted({-1,1,*(r["score"] for r in rows)}))

def threshold_sweep(hits,labels,candidates=None):
    rows=checked_hits(hits);labeled_hit_inventory(rows,labels)
    candidates=threshold_candidates(rows) if candidates is None else candidates
    if not isinstance(candidates,(tuple,list)) or not 1<=len(candidates)<=102:raise ValueError("Invalid thresholds")
    return tuple(threshold_evaluation(rows,labels,t) for t in sorted(set(candidates)))

def threshold_best(hits,labels,*,metric="f1",candidates=None):
    if metric not in ("f1","precision","recall","accuracy"):raise ValueError("Invalid metric")
    return max(threshold_sweep(hits,labels,candidates),key=lambda r:(r[metric],r["threshold"]))

def threshold_constrained(hits,labels,*,minimum_precision,minimum_recall=0):
    if any(type(v) not in (int,float) or not math.isfinite(v) or not 0<=v<=1 for v in (minimum_precision,minimum_recall)):raise ValueError("Invalid quality limits")
    rows=[r for r in threshold_sweep(hits,labels) if r["precision"]>=minimum_precision and r["recall"]>=minimum_recall]
    return max(rows,key=lambda r:(r["f1"],r["threshold"]),default=None)

def threshold_regression(previous,current,*,metric="f1",tolerance=0):
    if metric not in ("f1","precision","recall","accuracy") or type(tolerance) not in (int,float) or not math.isfinite(tolerance) or not 0<=tolerance<=1:raise ValueError("Invalid regression policy")
    delta=current[metric]-previous[metric]
    return {"metric":metric,"delta":delta,"ready":delta>=-tolerance}

def threshold_apply_calibration(index,evaluation):
    threshold=validate_threshold(evaluation["threshold"])
    return StrictThresholdIndex(index,threshold=threshold)
