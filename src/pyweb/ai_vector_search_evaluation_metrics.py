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

def ranked_ids(ids,limit):
    from itertools import islice
    if type(limit) is not int or not 1<=limit<=100:raise ValueError("Invalid ranking limit")
    return tuple(dict.fromkeys(islice(ids,limit)))

def precision_at_k(ids,relevant,k):
    return len(set(ranked_ids(ids,k)) & set(relevant))/k

def recall_at_k(ids,relevant,k):
    relevant=set(relevant)
    if not relevant:raise ValueError("Relevance required")
    return len(set(ranked_ids(ids,k)) & relevant)/len(relevant)

def hit_at_k(ids,relevant,k):
    return bool(set(ranked_ids(ids,k)) & set(relevant))

def reciprocal_rank(ids,relevant,k):
    relevant=set(relevant)
    return next((1/i for i,x in enumerate(ranked_ids(ids,k),1) if x in relevant),0.0)

def average_precision(ids,relevant,k):
    relevant=set(relevant)
    if not relevant:raise ValueError("Relevance required")
    hits=0;score=0.0
    for i,x in enumerate(ranked_ids(ids,k),1):
        if x in relevant:hits+=1;score+=hits/i
    return score/min(len(relevant),k)

def ndcg_at_k(ids,relevant,k):
    import math
    relevant=set(relevant)
    ranking=ranked_ids(ids,k)
    ideal=sum(1/math.log2(i+1) for i in range(1,min(len(relevant),k)+1))
    return sum(1/math.log2(i+1) for i,x in enumerate(ranking,1) if x in relevant)/ideal if ideal else 0.0

def missed_relevant(ids,relevant,k):
    return frozenset(relevant)-set(ranked_ids(ids,k))

def ranking_report(ids,relevant,k):
    ids=ranked_ids(ids,k);relevant=set(relevant)
    return {"precision":precision_at_k(ids,relevant,k),"recall":recall_at_k(ids,relevant,k),"mrr":reciprocal_rank(ids,relevant,k),"map":average_precision(ids,relevant,k),"ndcg":ndcg_at_k(ids,relevant,k),"hit":hit_at_k(ids,relevant,k)}

def evaluate_rankings(cases,k=5,maximum=100):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=10000:raise ValueError("Invalid case budget")
    cases=list(islice(cases,maximum+1))
    if not 1<=len(cases)<=maximum:raise ValueError("Invalid case count")
    reports=[ranking_report(ids,relevant,k) for ids,relevant in cases]
    return {"cases":len(reports),**{key:sum(r[key] for r in reports)/len(reports) for key in reports[0]}}

def ranking_false_positive_ids(ids,relevant,k):
    expected=set(relevant)
    return tuple(v for v in ranked_ids(ids,k) if v not in expected)

def ranking_true_positive_ids(ids,relevant,k):
    expected=set(relevant)
    return tuple(v for v in ranked_ids(ids,k) if v in expected)

def ranking_f1(ids,relevant,k):
    rows=ranked_ids(ids,k);expected=set(relevant)
    if not expected: raise ValueError('Relevance required')
    found=len(set(rows)&expected)
    return 2*found/(k+len(expected))

def ranking_case_reports(cases,*,k=5,maximum=100):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=10000: raise ValueError('Invalid case budget')
    rows=tuple(islice(cases,maximum+1))
    if not 1<=len(rows)<=maximum: raise ValueError('Invalid case count')
    return tuple(ranking_report(ids,relevant,k) for ids,relevant in rows)

def ranking_case_failures(reports,*,minimum_recall=0.5):
    if type(minimum_recall) not in (int,float) or not 0<=minimum_recall<=1 or not isinstance(reports,(tuple,list)) or len(reports)>10000: raise ValueError('Invalid quality policy')
    return tuple(i for i,v in enumerate(reports) if v['recall']<minimum_recall)

def ranking_require_recall(reports,*,minimum_recall=0.5):
    if ranking_case_failures(reports,minimum_recall=minimum_recall): raise ValueError('Recall quality gate failed')
    return True

def ranking_metric_deltas(previous,current):
    keys=('precision','recall','mrr','map','ndcg','hit')
    return {k:current[k]-previous[k] for k in keys}

def ranking_regression_gate(previous,current,*,maximum_drop=0.0):
    if type(maximum_drop) not in (int,float) or not 0<=maximum_drop<=1: raise ValueError('Invalid drop budget')
    changes=ranking_metric_deltas(previous,current)
    return {'ready':all(v>=-maximum_drop for v in changes.values()),'changes':changes}

def ranking_worst_case(reports,*,metric='recall'):
    if metric not in ('precision','recall','mrr','map','ndcg','hit') or not isinstance(reports,(list,tuple)) or not 1<=len(reports)<=10000: raise ValueError('Invalid report selection')
    return min(range(len(reports)),key=lambda i:reports[i][metric])

def ranking_quality_report(cases,*,k=5,maximum=100,minimum_recall=0.5):
    reports=ranking_case_reports(cases,k=k,maximum=maximum);failures=ranking_case_failures(reports,minimum_recall=minimum_recall)
    return {'cases':len(reports),'failed':failures,'ready':not failures,'mean_recall':sum(r['recall'] for r in reports)/len(reports)}
