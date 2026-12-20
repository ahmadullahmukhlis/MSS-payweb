def _ranking(values):
    if not isinstance(values,(list,tuple)) or len(values)>10000 or any(not isinstance(v,str) or not v for v in values) or len(set(values))!=len(values):
        raise ValueError("Invalid ranking")
    return tuple(values)

def reciprocal_rank(ranking,relevant):
    ranking=_ranking(ranking)
    truth=set(_ranking(relevant))
    return next((1/i for i,value in enumerate(ranking,1) if value in truth),0.0)

def first_relevant_rank(ranking,relevant):
    ranking=_ranking(ranking)
    truth=set(_ranking(relevant))
    return next((i for i,value in enumerate(ranking,1) if value in truth),None)

def missed_relevant(ranking,relevant):
    found=set(_ranking(ranking))
    return tuple(v for v in _ranking(relevant) if v not in found)

def irrelevant_results(ranking,relevant):
    truth=set(_ranking(relevant))
    return tuple(v for v in _ranking(ranking) if v not in truth)

def rank_displacement(before,after):
    before=_ranking(before)
    positions={v:i for i,v in enumerate(_ranking(after),1)}
    return {v:positions[v]-i for i,v in enumerate(before,1) if v in positions}
