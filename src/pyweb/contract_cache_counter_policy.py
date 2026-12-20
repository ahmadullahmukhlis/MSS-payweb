def _integer(value):
    if type(value) is not int or not -2**63<=value<2**63:
        raise ValueError("Invalid counter")
    return value

def increment_counter(value,amount=1):
    return _integer(_integer(value)+_integer(amount))

def decrement_counter(value,amount=1):
    return _integer(_integer(value)-_integer(amount))

def clamp_counter(value,minimum,maximum):
    value,minimum,maximum=map(_integer,(value,minimum,maximum))
    if minimum>maximum:
        raise ValueError("Invalid bounds")
    return min(maximum,max(minimum,value))

def counter_within(value,minimum,maximum):
    return clamp_counter(value,minimum,maximum)==value

def compare_and_increment(value,expected,amount=1):
    value,expected,amount=map(_integer,(value,expected,amount))
    return increment_counter(value,amount) if value==expected else None
