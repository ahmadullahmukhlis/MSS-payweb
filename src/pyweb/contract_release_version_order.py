import re

def compare_release(left,right):
    """Compare numeric stable release triplets, without prerelease semantics."""
    def parse(value):
        if not isinstance(value,str) or len(value)>64 or not re.fullmatch(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)",value):
            raise ValueError("Expected a stable release triplet")
        return tuple(map(int,value.split(".")))
    a,b=parse(left),parse(right)
    return (a>b)-(a<b)
