def evaluate(cases,search,*,k=5):
    if type(k) is not int or not 1<=k<=100: raise ValueError("Invalid cutoff")
    metrics=[]
    for query,relevant in cases:
        relevant=set(relevant)
        if not relevant: raise ValueError("Expected relevant IDs")
        hits=list(search(query,limit=k))[:k]
        seen=set()
        reciprocal=0.0
        for rank,hit in enumerate(hits,1):
            key=hit["id"]
            if key in relevant and key not in seen:
                seen.add(key)
                if not reciprocal: reciprocal=1/rank
        metrics.append((len(seen)/k,len(seen)/len(relevant),reciprocal))
        if len(metrics)>10000: raise ValueError("Too many evaluation cases")
    if not metrics: raise ValueError("No evaluation cases")
    return dict(zip(("precision_at_k","recall_at_k","mrr"),(sum(row[i] for row in metrics)/len(metrics) for i in range(3))))
