"""Compare median and p95 against baseline with absolute noise allowances."""
from math import isfinite

def compare_benchmarks(baseline,candidate,*,max_ratio=1.1,noise_seconds=0.0):
    if any(type(v) not in (int,float) or not isfinite(v) for v in (max_ratio,noise_seconds)) or not 1<=max_ratio<=100 or not 0<=noise_seconds<=60: raise ValueError("Invalid regression policy")
    for row in (baseline,candidate):
        if not isinstance(row,dict) or type(row.get("samples")) is not int or not 1<=row["samples"]<=10000: raise ValueError("Invalid benchmark")
        for k in ("median_seconds","p95_seconds"):
            v=row.get(k)
            if type(v) not in (int,float) or not isfinite(v) or not 0<=v<=86400: raise ValueError("Invalid timing")
        if row["median_seconds"]>row["p95_seconds"]: raise ValueError("Invalid percentile order")
    if baseline["samples"]!=candidate["samples"]: raise ValueError("Sample counts differ")
    budgets={k:baseline[k]*max_ratio+noise_seconds for k in ("median_seconds","p95_seconds")}
    failed=tuple(k for k,v in budgets.items() if candidate[k]>v)
    return {"ready":not failed,"failed":failed,"budgets":budgets}

def compare_benchmark_suite(baselines,candidates,*,policies=None,maximum=1000):
    """Require a matching named suite; evaluate every case using the existing gate."""
    if type(maximum) is not int or not 1<=maximum<=10000:
        raise ValueError("Invalid benchmark inventory budget")
    if not isinstance(baselines,dict) or not isinstance(candidates,dict) or not 1<=len(baselines)<=maximum or len(candidates)!=len(baselines) or set(baselines)!=set(candidates):
        raise ValueError("Mismatched benchmark inventory")
    if any(not isinstance(name,str) or not name.strip() or len(name)>256 or not name.isprintable() for name in baselines):
        raise ValueError("Invalid benchmark name")
    policies={} if policies is None else policies
    if not isinstance(policies,dict) or not set(policies)<=set(baselines):
        raise ValueError("Unknown benchmark policy")
    for policy in policies.values():
        if not isinstance(policy,dict) or not set(policy)<={"max_ratio","noise_seconds"}:
            raise ValueError("Invalid benchmark policy")
    reports={}
    for name in sorted(baselines):
        reports[name]=compare_benchmarks(baselines[name],candidates[name],**policies.get(name,{}))
    failed=tuple(name for name,report in reports.items() if not report["ready"])
    return {"ready":not failed,"failed":failed,"cases":reports,"total":len(reports)}
