from time import sleep

def work_until(queue,stop,*,idle_seconds=1,pause=sleep,max_iterations=None,max_polls=None):
    if not callable(stop) or not callable(pause) or type(idle_seconds) not in (int,float) or not 0<idle_seconds<=60:raise ValueError("Invalid worker configuration")
    for value in (max_iterations,max_polls):
        if value is not None and (type(value) is not int or not 1<=value<=1000000):raise ValueError("Invalid worker budget")
    iterations=polls=0
    while not stop():
        if max_polls is not None and polls>=max_polls:break
        polls+=1
        if queue.once():
            iterations+=1
            if max_iterations is not None and iterations>=max_iterations:break
        elif (max_polls is None or polls<max_polls) and not stop():pause(idle_seconds)
    return iterations
