import time
import math

def eventually(assertion,*,timeout=2,interval=.05,clock=time.monotonic,sleep=time.sleep):
    if not math.isfinite(timeout) or not math.isfinite(interval) or not 0<=timeout<=120 or not 0<interval<=10:
        raise ValueError("Invalid polling configuration")
    deadline=clock()+timeout
    while True:
        try:return assertion()
        except AssertionError:
            remaining=deadline-clock()
            if remaining<=0:raise
            sleep(min(interval,remaining))
