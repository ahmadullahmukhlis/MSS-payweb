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
