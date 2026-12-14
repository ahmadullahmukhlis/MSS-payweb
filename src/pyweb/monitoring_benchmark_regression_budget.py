from time import perf_counter
import math
def benchmark(operation,*,samples=20,warmup=3,clock=perf_counter):
    if not callable(operation) or type(samples) is not int or not 1<=samples<=10000 or type(warmup) is not int or not 0<=warmup<=1000:raise ValueError("Invalid benchmark settings")
    for _ in range(warmup):operation()
    timings=[]
    for _ in range(samples):
        start=clock()
        operation()
        timings.append(max(0,clock()-start))
    timings.sort()
    return {"samples":samples,"median_seconds":(timings[(samples-1)//2]+timings[samples//2])/2,"p95_seconds":timings[math.ceil(samples*.95)-1]}
def require_budget(result,max_p95):
    if not math.isfinite(max_p95) or max_p95<=0:raise ValueError("Invalid budget")
    if result["p95_seconds"]>max_p95:raise AssertionError("Performance budget exceeded")
