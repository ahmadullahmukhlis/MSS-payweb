from collections.abc import Mapping

def required_when(data, field, trigger, expected):
    if not isinstance(data,Mapping): raise TypeError("Expected mapping")
    if trigger not in data or data[trigger]!=expected: return True
    return field in data and data[field] is not None and (not isinstance(data[field],str) or bool(data[field].strip()))

def prohibited_when(data, field, trigger, expected):
    if not isinstance(data,Mapping): raise TypeError("Expected mapping")
    return trigger not in data or data[trigger]!=expected or field not in data
