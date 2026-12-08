import math
import time

def benchmark(operation,*,iterations=100,warmup=10,clock=time.perf_counter_ns):
    if not callable(operation) or type(iterations) is not int or not 1<=iterations<=100000 or type(warmup) is not int or not 0<=warmup<=10000:raise ValueError("Invalid benchmark")
    for _ in range(warmup):operation()
    samples=[]
    for _ in range(iterations):
        start=clock()
        operation()
        elapsed=clock()-start
        if elapsed<0:raise ValueError("Nonmonotonic clock")
        samples.append(elapsed/1e6)
    samples.sort()
    def percentile(p):return samples[max(0,math.ceil(len(samples)*p)-1)]
    return {"iterations":iterations,"mean_ms":sum(samples)/len(samples),"p50_ms":percentile(.5),"p95_ms":percentile(.95),"p99_ms":percentile(.99),"max_ms":samples[-1]}
