import asyncio
from time import monotonic
async def sample_delay(*,interval=0.05,samples=10,clock=monotonic,sleep=asyncio.sleep):
    if type(interval) not in (int,float) or not 0<interval<=10 or type(samples) is not int or not 1<=samples<=1000:raise ValueError("Invalid sample settings")
    values=[]
    for _ in range(samples):
        start=clock()
        await sleep(interval)
        values.append(max(0,clock()-start-interval))
    return {"samples":samples,"max_delay_seconds":max(values),"mean_delay_seconds":sum(values)/samples}

def delay_settings(interval,samples):
    import math
    if type(interval) not in (int,float) or not math.isfinite(interval) or not 0<interval<=10 or type(samples) is not int or not 1<=samples<=1000 or interval*samples>600:raise ValueError('Invalid delay sampling budget')
    return interval,samples

def delay_inventory(values):
    import math
    from itertools import islice
    rows=tuple(islice(values,1001))
    if not 1<=len(rows)<=1000 or any(type(v) not in (int,float) or not math.isfinite(v) or v<0 for v in rows):raise ValueError('Invalid delay samples')
    return rows

def delay_percentile(values,p):
    import math
    rows=sorted(delay_inventory(values))
    if type(p) not in (int,float) or not math.isfinite(p) or not 0<p<=100:raise ValueError('Invalid percentile')
    return rows[math.ceil(len(rows)*p/100)-1]

def delay_summary(values):
    import math
    rows=delay_inventory(values)
    return {'samples':len(rows),'max_delay_seconds':max(rows),'mean_delay_seconds':math.fsum(rows)/len(rows),'p50_seconds':delay_percentile(rows,50),'p95_seconds':delay_percentile(rows,95),'p99_seconds':delay_percentile(rows,99)}

def delay_exceedances(values,threshold):
    import math
    if type(threshold) not in (int,float) or not math.isfinite(threshold) or threshold<0:raise ValueError('Invalid threshold')
    rows=delay_inventory(values)
    return sum(v>threshold for v in rows)

def delay_slo(values,*,threshold,target=.95):
    import math
    if type(target) not in (int,float) or not math.isfinite(target) or not 0<=target<=1:raise ValueError('Invalid target')
    rows=delay_inventory(values);ratio=1-delay_exceedances(rows,threshold)/len(rows)
    return {'ratio':ratio,'target':target,'met':ratio>=target}

def delay_require_slo(values,**policy):
    result=delay_slo(values,**policy)
    if not result['met']:raise RuntimeError('Event loop delay objective missed')
    return result

async def sample_delay_values(*,interval=.05,samples=10,clock=monotonic,sleep=asyncio.sleep):
    import math
    delay_settings(interval,samples)
    values=[]
    for _ in range(samples):
        start=clock();await sleep(interval);end=clock()
        if not all(type(v) in (int,float) and math.isfinite(v) for v in (start,end)) or end<start:raise ValueError('Invalid monotonic clock')
        values.append(max(0,end-start-interval))
    return tuple(values)

async def sample_delay_report(**options):
    return delay_summary(await sample_delay_values(**options))

async def sample_delay_checked(*,threshold,target=.95,**options):
    values=await sample_delay_values(**options)
    return {**delay_summary(values),'slo':delay_require_slo(values,threshold=threshold,target=target)}
