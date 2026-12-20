def _window(start,end):
    if type(start) is not int or type(end) is not int or start>=end:
        raise ValueError("Invalid interval")
    return start,end

def contains_time(start,end,point):
    _window(start,end)
    if type(point) is not int:
        raise ValueError("Invalid point")
    return start<=point<end

def window_duration(start,end):
    _window(start,end)
    return end-start

def intersect_windows(a,b):
    x,y=_window(*a)
    u,v=_window(*b)
    return (max(x,u),min(y,v)) if max(x,u)<min(y,v) else None

def shift_window(start,end,delta):
    _window(start,end)
    if type(delta) is not int:
        raise ValueError("Invalid shift")
    return start+delta,end+delta

def split_window(start,end,point):
    _window(start,end)
    if type(point) is not int or not start<point<end:
        raise ValueError("Invalid split")
    return (start,point),(point,end)
