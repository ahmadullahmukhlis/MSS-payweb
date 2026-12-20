from collections.abc import Sequence
def array_cardinality(value, *, minimum=0, maximum=1000, item_rule=None):
    if type(minimum) is not int or type(maximum) is not int or not 0<=minimum<=maximum:
        raise ValueError("Invalid array bounds")
    if item_rule is not None and not callable(item_rule):
        raise TypeError("Expected callable rule")
    if not isinstance(value,Sequence) or isinstance(value,(str,bytes,bytearray)):
        return False
    return minimum<=len(value)<=maximum and (item_rule is None or all(item_rule(item) for item in value))
