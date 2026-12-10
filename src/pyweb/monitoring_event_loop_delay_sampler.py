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
