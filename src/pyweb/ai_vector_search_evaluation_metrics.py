def retrieval_metrics(index,cases,*,limit=5,max_cases=100):
    if type(limit) is not int or not 1<=limit<=100 or type(max_cases) is not int or not 1<=max_cases<=10000:raise ValueError("Invalid evaluation budget")
    count=0
    recall=0.0
    reciprocal=0.0
    for vector,relevant in cases:
        if count>=max_cases:raise ValueError("Case budget exceeded")
        expected=set(relevant)
        if not expected:raise ValueError("Expected relevance labels")
        ids=list(dict.fromkeys(hit["id"] for hit in index.search(vector,limit)))[:limit]
        recall+=len(expected.intersection(ids))/len(expected)
        reciprocal+=next((1/rank for rank,identity in enumerate(ids,1) if identity in expected),0)
        count+=1
    if not count:raise ValueError("Evaluation cases required")
    return {"cases":count,"recall_at_k":recall/count,"mrr_at_k":reciprocal/count}
