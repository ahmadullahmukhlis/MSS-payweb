from time import sleep

def work_until(queue,stop,*,idle_seconds=1,pause=sleep):
    if not callable(stop) or not 0<idle_seconds<=60:raise ValueError("Invalid worker configuration")
    iterations=0
    while not stop():
        if queue.once():iterations+=1
        elif not stop():pause(idle_seconds)
    return iterations
