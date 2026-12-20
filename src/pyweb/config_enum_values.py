from enum import Enum

def enum_value(enum_type, value, *, case_sensitive=True):
    if not isinstance(enum_type,type) or not issubclass(enum_type,Enum):
        raise TypeError("Expected enum class")
    if isinstance(value,enum_type): return value
    if case_sensitive or not isinstance(value,str): return enum_type(value)
    matches=[m for m in enum_type if isinstance(m.value,str) and m.value.casefold()==value.casefold()]
    if len(matches)!=1: raise ValueError("Unknown or ambiguous enum value")
    return matches[0]
