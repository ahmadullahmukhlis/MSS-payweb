from enum import Enum

def enum_value(enum_type, value, *, case_sensitive=True):
    if not isinstance(enum_type,type) or not issubclass(enum_type,Enum):
        raise TypeError("Expected enum class")
    if isinstance(value,enum_type): return value
    if case_sensitive or not isinstance(value,str): return enum_type(value)
    matches=[m for m in enum_type if isinstance(m.value,str) and m.value.casefold()==value.casefold()]
    if len(matches)!=1: raise ValueError("Unknown or ambiguous enum value")
    return matches[0]


def enum_name(enum_type,value,*,case_sensitive=True):
    if not isinstance(enum_type,type) or not issubclass(enum_type,Enum):raise TypeError("Expected enum class")
    if type(case_sensitive) is not bool or not isinstance(value,str):raise ValueError("Invalid enum name")
    if case_sensitive:
        try:return enum_type[value]
        except KeyError:raise ValueError("Unknown enum name") from None
    matches=[member for name,member in enum_type.__members__.items() if name.casefold()==value.casefold()]
    if len(matches)!=1:raise ValueError("Unknown or ambiguous enum name")
    return matches[0]
