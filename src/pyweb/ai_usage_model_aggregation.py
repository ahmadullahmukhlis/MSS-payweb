"""Aggregate validated provider token counts without retaining response content."""
from itertools import islice
from .ai_usage import CompletionResult
def aggregate_usage(results,*,maximum=1000,max_models=100,max_total_tokens=None,max_model_tokens=None):
    if type(maximum) is not int or not 1<=maximum<=10000 or type(max_models) is not int or not 1<=max_models<=1000:
        raise ValueError("Invalid usage policy")
    for cap in (max_total_tokens,max_model_tokens):
        if cap is not None and (type(cap) is not int or not 0<=cap<=10**13):
            raise ValueError("Invalid token ceiling")
    rows=list(islice(results,maximum+1))
    if len(rows)>maximum: raise ValueError("Usage inventory exceeded")
    totals={}
    total=0
    for row in rows:
        if not isinstance(row,CompletionResult) or not isinstance(row.model,str) or not 1<=len(row.model)<=128 or any(ord(c)<32 or ord(c)==127 for c in row.model) or any(type(v) is not int or not 0<=v<=10**9 for v in (row.input_tokens,row.output_tokens,row.total_tokens)) or row.total_tokens!=row.input_tokens+row.output_tokens:
            raise ValueError("Invalid usage record")
        bucket=totals.setdefault(row.model,dict(calls=0,input_tokens=0,output_tokens=0,total_tokens=0))
        if len(totals)>max_models: raise ValueError("Model inventory exceeded")
        bucket["calls"]+=1
        for key in ("input_tokens","output_tokens","total_tokens"): bucket[key]+=getattr(row,key)
        total+=row.total_tokens
        if max_total_tokens is not None and total>max_total_tokens:
            raise ValueError("Total token ceiling exceeded")
        if max_model_tokens is not None and bucket["total_tokens"]>max_model_tokens:
            raise ValueError("Model token ceiling exceeded")
    return {"models":dict(sorted(totals.items())),"calls":len(rows),"total_tokens":sum(r["total_tokens"] for r in totals.values())}


def usage_totals(results,**limits):
    report=aggregate_usage(results,**limits)
    return {key:sum(v[key] for v in report['models'].values()) for key in ('input_tokens','output_tokens','total_tokens','calls')}


def usage_model_names(results,**limits):
    return tuple(aggregate_usage(results,**limits)['models'])


def usage_by_model(results,model,**limits):
    return aggregate_usage(results,**limits)['models'].get(model,{'calls':0,'input_tokens':0,'output_tokens':0,'total_tokens':0})


def usage_top_models(results,*,limit=10,**limits):
    if type(limit) is not int or not 1<=limit<=1000: raise ValueError('Invalid limit')
    models=aggregate_usage(results,**limits)['models']
    return tuple(sorted(models,key=lambda m:(-models[m]['total_tokens'],m))[:limit])


def usage_output_ratio(results,**limits):
    totals=usage_totals(results,**limits)
    return totals['output_tokens']/totals['total_tokens'] if totals['total_tokens'] else None


def usage_budget_remaining(results,*,budget,**limits):
    if type(budget) is not int or not 0<=budget<=10**13: raise ValueError('Invalid budget')
    return max(0,budget-aggregate_usage(results,**limits)['total_tokens'])


def usage_budget_status(results,*,budget,**limits):
    if type(budget) is not int or not 0<=budget<=10**13: raise ValueError('Invalid budget')
    used=aggregate_usage(results,**limits)['total_tokens']
    return {'used':used,'remaining':max(0,budget-used),'overage':max(0,used-budget),'within_budget':used<=budget}


def usage_model_budget_status(results,budgets,**limits):
    if not isinstance(budgets,dict) or len(budgets)>1000 or any(not isinstance(k,str) or type(v) is not int or not 0<=v<=10**13 for k,v in budgets.items()): raise ValueError('Invalid model budgets')
    models=aggregate_usage(results,**limits)['models']
    return {m:{'used':models.get(m,{}).get('total_tokens',0),'budget':cap,'within_budget':models.get(m,{}).get('total_tokens',0)<=cap} for m,cap in sorted(budgets.items())}


def usage_average_per_call(results,**limits):
    from fractions import Fraction
    v=usage_totals(results,**limits)
    return Fraction(v['total_tokens'],v['calls']) if v['calls'] else None


def usage_json_report(results,**limits):
    import json
    return json.dumps(aggregate_usage(results,**limits),sort_keys=True,separators=(',',':'))

