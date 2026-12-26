"""Stable ranking helpers for finite, bounded collections."""
from itertools import islice
from fractions import Fraction

def _ordered(values,key,reverse):
    if type(reverse) is not bool: raise ValueError("Invalid direction")
    items=list(islice(values,100001))
    if len(items)>100000: raise ValueError("Ranking limit exceeded")
    return sorted([(key(item),i,item) for i,item in enumerate(items)],key=lambda row:row[0],reverse=reverse)

def _groups(values,key,reverse):
    from itertools import groupby
    return [list(group) for _,group in groupby(_ordered(values,key,reverse),key=lambda row:row[0])]

def rank_rows(values,*,key=lambda x:x,reverse=False,method="competition"):
    if method not in ("competition","dense","ordinal","average","modified"): raise ValueError("Unknown ranking")
    groups=_groups(values,key,reverse)
    output=[]
    offset=0
    for dense,group in enumerate(groups,1):
        for i,(_,_,item) in enumerate(group,1):
            rank={"competition":offset+1,"dense":dense,"ordinal":offset+i,
                  "average":Fraction(2*offset+len(group)+1,2),"modified":offset+len(group)}[method]
            output.append((item,rank))
        offset+=len(group)
    return tuple(output)

def dense_rank(values,**kwargs): return rank_rows(values,method="dense",**kwargs)
def ordinal_rank(values,**kwargs): return rank_rows(values,method="ordinal",**kwargs)
def average_rank(values,**kwargs): return rank_rows(values,method="average",**kwargs)
def modified_rank(values,**kwargs): return rank_rows(values,method="modified",**kwargs)

def percent_rank(values,**kwargs):
    rows=rank_rows(values,**kwargs)
    return tuple((item,Fraction(rank-1,max(1,len(rows)-1))) for item,rank in rows)

def cumulative_distribution(values,**kwargs):
    rows=modified_rank(values,**kwargs)
    return tuple((item,Fraction(rank,len(rows))) for item,rank in rows)

def top_with_ties(values,count,*,key=lambda x:x,reverse=True):
    if type(count) is not int or count<0: raise ValueError("Invalid count")
    return tuple(item for item,rank in rank_rows(values,key=key,reverse=reverse) if rank<=count)

def tie_groups(values,*,key=lambda x:x,reverse=False):
    return tuple(tuple(row[2] for row in group) for group in _groups(values,key,reverse))

def rank_original_order(values,*,key=lambda x:x,reverse=False,method="competition"):
    items=list(islice(values,100001))
    if len(items)>100000: raise ValueError("Ranking limit exceeded")
    ranked=rank_rows(enumerate(items),key=lambda pair:key(pair[1]),reverse=reverse,method=method)
    return tuple(rank for _,rank in sorted(ranked,key=lambda row:row[0][0]))
