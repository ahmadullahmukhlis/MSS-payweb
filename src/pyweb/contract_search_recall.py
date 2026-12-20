def retrieval_at_k(ranking, relevant, k):
    """Return precision and recall for unique ranked string identifiers."""
    if type(k) is not int or not 1<=k<=10000:
        raise ValueError("Invalid cutoff")
    if not isinstance(ranking,(tuple,list)) or not isinstance(relevant,(tuple,list,set,frozenset)) or len(ranking)>10000 or len(relevant)>10000:
        raise ValueError("Invalid inventory")
    if any(not isinstance(x,str) or not x for x in list(ranking)+list(relevant)) or len(set(ranking))!=len(ranking):
        raise ValueError("Invalid identifiers")
    truth=set(relevant)
    hits=len(set(ranking[:k]) & truth)
    return {"hits":hits,"precision":hits/k,"recall":hits/len(truth) if truth else 0.0}
