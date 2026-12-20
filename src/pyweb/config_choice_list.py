def choice_list(value, allowed, *, separator=",", maximum=100):
    if not isinstance(value,str) or not isinstance(separator,str) or not separator or type(maximum) is not int or maximum<1:
        raise ValueError("Invalid list configuration")
    choices=tuple(x.strip() for x in value.split(separator)) if value.strip() else ()
    if len(choices)>maximum or any(not x or x not in allowed for x in choices) or len(set(choices))!=len(choices):
        raise ValueError("Invalid choices")
    return choices
