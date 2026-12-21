"""Combine ranked identifiers without mixing incomparable raw similarity scores."""
from fractions import Fraction
from itertools import islice
def fuse_rankings(rankings,*,limit=10,constant=60,maximum=1000,weights=None):
    if any(type(v) is not int for v in (limit,constant,maximum)) or not 1<=limit<=100 or not 1<=constant<=1000 or not 1<=maximum<=10000:
        raise ValueError("Invalid fusion policy")
    sources=list(islice(rankings,17))
    if not 1<=len(sources)<=16: raise ValueError("Invalid source inventory")
    if weights is None:
        weights=[1]*len(sources)
    else:
        if isinstance(weights,(str,bytes)): raise ValueError("Invalid source weights")
        try:
            weights=list(islice(weights,17))
        except TypeError as exc:
            raise ValueError("Invalid source weights") from exc
        if len(weights)!=len(sources) or any(type(w) is not int or not 0<=w<=1000 for w in weights) or not any(weights):
            raise ValueError("Invalid source weights")
    totals={}
    for source,weight in zip(sources,weights,strict=True):
        if isinstance(source,str): raise ValueError("Expected ranking")
        rows=list(islice(source,maximum+1))
        if len(rows)>maximum or any(not isinstance(k,str) or not 1<=len(k)<=256 for k in rows) or len(set(rows))!=len(rows):
            raise ValueError("Invalid ranking")
        if not weight: continue
        for rank,key in enumerate(rows,1):
            totals[key]=totals.get(key,Fraction(0))+Fraction(weight,constant+rank)
    return [{"id":k,"score":float(totals[k])} for k in sorted(totals,key=lambda k:(-totals[k],k))[:limit]]


def ranking_inventory(rankings,*,maximum=1000):
    if type(maximum) is not int or not 1<=maximum<=10000 or isinstance(rankings,(str,bytes)): raise ValueError('Invalid ranking policy')
    sources=tuple(islice(rankings,17))
    if not 1<=len(sources)<=16: raise ValueError('Invalid source count')
    rows=[]
    for source in sources:
        if isinstance(source,(str,bytes)): raise ValueError('Expected ranking')
        row=tuple(islice(source,maximum+1))
        if len(row)>maximum or any(not isinstance(k,str) or not 1<=len(k)<=256 for k in row) or len(set(row))!=len(row): raise ValueError('Invalid ranking')
        rows.append(row)
    return tuple(rows)


def rank_positions(rankings):
    rows=ranking_inventory(rankings);result={}
    for i,row in enumerate(rows):
        for rank,key in enumerate(row,1): result.setdefault(key,{})[i]=rank
    return result


def rank_source_counts(rankings):
    return {k:len(v) for k,v in rank_positions(rankings).items()}


def rank_consensus(rankings,*,minimum=2):
    rows=ranking_inventory(rankings)
    if type(minimum) is not int or not 1<=minimum<=len(rows): raise ValueError('Invalid consensus')
    return tuple(sorted(k for k,n in rank_source_counts(rows).items() if n>=minimum))


def fuse_consensus(rankings,*,minimum=2,limit=10,constant=60,weights=None):
    rows=ranking_inventory(rankings);accepted=set(rank_consensus(rows,minimum=minimum))
    # Preserve original ranks by computing the scores before filtering.
    if type(limit) is not int or not 1<=limit<=100: raise ValueError('Invalid fusion limit')
    positions=rank_positions(rows);weights=[1]*len(rows) if weights is None else tuple(weights)
    fuse_rankings(rows,limit=1,constant=constant,weights=weights)
    scores={k:sum((Fraction(weights[i],constant+rank) for i,rank in positions[k].items()),Fraction(0)) for k in accepted}
    return [{'id':k,'score':float(scores[k])} for k in sorted(scores,key=lambda k:(-scores[k],k))[:limit] if scores[k]>0]


def rank_overlap(left,right):
    a,b=map(set,ranking_inventory([left,right]));return len(a&b)/len(a|b) if a or b else 1.0


def rank_pairwise_overlap(rankings):
    rows=ranking_inventory(rankings)
    return {(i,j):rank_overlap(a,b) for i,a in enumerate(rows) for j,b in enumerate(rows) if i<j}


def rank_best_positions(rankings):
    return {k:min(v.values()) for k,v in rank_positions(rankings).items()}


def fusion_report(rankings,*,limit=10,constant=60,weights=None):
    rows=ranking_inventory(rankings);hits=fuse_rankings(rows,limit=limit,constant=constant,weights=weights);positions=rank_positions(rows)
    return {'sources':len(rows),'candidates':len(positions),'results':[dict(hit,ranks=positions[hit['id']]) for hit in hits]}


def fusion_authorized(rankings,*,actor,authorize,limit=10,constant=60,weights=None):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize): raise PermissionError('Retrieval denied')
    rows=ranking_inventory(rankings);accepted={k for k in rank_positions(rows) if sync_call(authorize,actor,k) is True}
    return fuse_rankings([tuple(k for k in row if k in accepted) for row in rows],limit=limit,constant=constant,weights=weights)

def rank_source_count(rankings):
    return len(ranking_inventory(rankings))

def rank_candidate_ids(rankings):
    return tuple(sorted(rank_positions(rankings)))

def rank_unique_candidates(rankings):
    return tuple(sorted(k for k,v in rank_source_counts(rankings).items() if v==1))

def rank_missing_sources(rankings,identity):
    rows=ranking_inventory(rankings)
    if not isinstance(identity,str) or not identity: raise ValueError('Invalid identity')
    return tuple(i for i,row in enumerate(rows) if identity not in row)

def rank_mean_positions(rankings):
    return {k:Fraction(sum(v.values()),len(v)) for k,v in rank_positions(rankings).items()}

def rank_worst_positions(rankings):
    return {k:max(v.values()) for k,v in rank_positions(rankings).items()}

def rank_coverage(rankings):
    rows=ranking_inventory(rankings)
    return {k:Fraction(v,len(rows)) for k,v in rank_source_counts(rows).items()}

def rank_intersection(rankings):
    rows=ranking_inventory(rankings)
    return tuple(sorted(set.intersection(*(set(row) for row in rows))))

def rank_prefix_inventory(rankings,count):
    if type(count) is not int or not 1<=count<=1000: raise ValueError('Invalid prefix')
    return tuple(row[:count] for row in ranking_inventory(rankings))

def fusion_consensus_report(rankings,*,minimum=2,limit=10,constant=60,weights=None):
    rows=ranking_inventory(rankings);selected=fuse_consensus(rows,minimum=minimum,limit=limit,constant=constant,weights=weights)
    return {'candidates':len(rank_positions(rows)),'consensus':rank_consensus(rows,minimum=minimum),'selected':selected}
