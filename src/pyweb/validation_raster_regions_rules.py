"""Check integer crop rectangles against image and tiling constraints. Use these rule factories in FormRequest schemas."""
from .validation import Rule
def _parse(value):
    if type(value) is not list or not 1 <= len(value) <= 256:
        return None
    for r in value:
        if type(r) is not list or len(r) != 4 or not all(type(n) is int and 0 <= n <= 2**31 for n in r):
            return None
        if not r[2] or not r[3]:
            return None
    return value


def inside_canvas(width, height):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return all(a+w <= width and b+h <= height for a,b,w,h in x)

    return Rule(check, "Invalid inside canvas.")


def non_overlapping():
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        from itertools import combinations
        return all(a+w <= c or c+u <= a or b+h <= d or d+v <= b for (a,b,w,h),(c,d,u,v) in combinations(x, 2))

    return Rule(check, "Invalid non overlapping.")


def aspect_ratio(horizontal, vertical):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return all(w * vertical == h * horizontal for _,_,w,h in x)

    return Rule(check, "Invalid aspect ratio.")


def pixel_budget(maximum):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return sum(w*h for _,_,w,h in x) <= maximum

    return Rule(check, "Invalid pixel budget.")


def tile_alignment(size):
    if size <= 0:
        raise ValueError("Invalid tile size")

    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return all(n % size == 0 for r in x for n in r)

    return Rule(check, "Invalid tile alignment.")
