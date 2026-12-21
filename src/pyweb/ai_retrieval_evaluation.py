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

def retrieval_hit_ids(hits,*,k=5):
    from itertools import islice
    if type(k) is not int or not 1<=k<=100: raise ValueError('Invalid cutoff')
    rows=tuple(islice(hits,k))
    if any(not isinstance(row,dict) or not isinstance(row.get('id'),str) or not row['id'] for row in rows): raise ValueError('Invalid hits')
    return tuple(row['id'] for row in rows)

def retrieval_relevant_ids(relevant):
    from itertools import islice
    if isinstance(relevant,(str,bytes)): raise ValueError('Invalid relevant IDs')
    rows=tuple(islice(relevant,10001))
    if not 1<=len(rows)<=10000 or any(not isinstance(v,str) or not v for v in rows): raise ValueError('Invalid relevant IDs')
    return frozenset(rows)

def retrieval_matched_ids(hits,relevant,*,k=5):
    wanted=retrieval_relevant_ids(relevant)
    return tuple(dict.fromkeys(v for v in retrieval_hit_ids(hits,k=k) if v in wanted))

def retrieval_missing_ids(hits,relevant,*,k=5):
    wanted=retrieval_relevant_ids(relevant)
    return tuple(sorted(wanted-set(retrieval_hit_ids(hits,k=k))))

def retrieval_first_rank(hits,relevant,*,k=5):
    wanted=retrieval_relevant_ids(relevant)
    return next((i for i,v in enumerate(retrieval_hit_ids(hits,k=k),1) if v in wanted),None)

def retrieval_duplicate_ids(hits,*,k=5):
    from collections import Counter
    return tuple(v for v,n in Counter(retrieval_hit_ids(hits,k=k)).items() if n>1)

def retrieval_case_report(hits,relevant,*,k=5):
    ids=retrieval_hit_ids(hits,k=k);wanted=retrieval_relevant_ids(relevant);found=set(ids)&wanted;rank=next((i for i,v in enumerate(ids,1) if v in wanted),None)
    return {'precision_at_k':len(found)/k,'recall_at_k':len(found)/len(wanted),'mrr':1/rank if rank else 0.0,'missing':tuple(sorted(wanted-found))}

def retrieval_case_reports(cases,search,*,k=5,maximum=1000):
    from itertools import islice
    if not callable(search) or type(maximum) is not int or not 1<=maximum<=10000 or type(k) is not int or not 1<=k<=100: raise ValueError('Invalid evaluation policy')
    rows=tuple(islice(cases,maximum+1))
    if not 1<=len(rows)<=maximum: raise ValueError('Invalid case budget')
    return tuple(retrieval_case_report(search(q,limit=k),ids,k=k) for q,ids in rows)

def retrieval_worst_cases(reports,*,minimum_recall=0.5):
    if type(minimum_recall) not in (float,int) or not 0<=minimum_recall<=1 or not isinstance(reports,(list,tuple)) or len(reports)>10000: raise ValueError('Invalid report selection')
    return tuple(i for i,r in enumerate(reports) if r['recall_at_k']<minimum_recall)

def retrieval_require_quality(reports,*,minimum_recall=0.5):
    failed=retrieval_worst_cases(reports,minimum_recall=minimum_recall)
    if failed: raise ValueError('Retrieval quality gate failed')
    return True
