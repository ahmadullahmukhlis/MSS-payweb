"""Combine ranked identifiers without mixing incomparable raw similarity scores."""
from fractions import Fraction
from itertools import islice
def fuse_rankings(rankings,*,limit=10,constant=60,maximum=1000):
    if any(type(v) is not int for v in (limit,constant,maximum)) or not 1<=limit<=100 or not 1<=constant<=1000 or not 1<=maximum<=10000:
        raise ValueError("Invalid fusion policy")
    sources=list(islice(rankings,17))
    if not 1<=len(sources)<=16: raise ValueError("Invalid source inventory")
    totals={}
    for source in sources:
        if isinstance(source,str): raise ValueError("Expected ranking")
        rows=list(islice(source,maximum+1))
        if len(rows)>maximum or any(not isinstance(k,str) or not 1<=len(k)<=256 for k in rows) or len(set(rows))!=len(rows):
            raise ValueError("Invalid ranking")
        for rank,key in enumerate(rows,1):
            totals[key]=totals.get(key,Fraction(0))+Fraction(1,constant+rank)
    return [{"id":k,"score":float(totals[k])} for k in sorted(totals,key=lambda k:(-totals[k],k))[:limit]]
