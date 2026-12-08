from time import monotonic

def drain(queue,*,max_iterations=100,max_seconds=30,clock=monotonic):
    if type(max_iterations) is not int or not 1<=max_iterations<=10000 or not 0<max_seconds<=3600:raise ValueError("Invalid drain bounds")
    started=clock()
    processed=0
    for _ in range(max_iterations):
        if clock()-started>=max_seconds:return {"iterations":processed,"reason":"deadline"}
        if not queue.once():return {"iterations":processed,"reason":"idle"}
        processed+=1
    return {"iterations":processed,"reason":"limit"}
