from collections.abc import Mapping

def required_when(data, field, trigger, expected):
    if not isinstance(data,Mapping): raise TypeError("Expected mapping")
    if trigger not in data or data[trigger]!=expected: return True
    return field in data and data[field] is not None and (not isinstance(data[field],str) or bool(data[field].strip()))

def prohibited_when(data, field, trigger, expected):
    if not isinstance(data,Mapping): raise TypeError("Expected mapping")
    return trigger not in data or data[trigger]!=expected or field not in data

def present(data,field):
    if not isinstance(data,Mapping): raise TypeError('Expected mapping')
    return field in data and data[field] is not None and (not isinstance(data[field],str) or bool(data[field].strip()))

def required_unless(data,field,trigger,expected):
    if not isinstance(data,Mapping): raise TypeError('Expected mapping')
    return trigger in data and data[trigger]==expected or present(data,field)

def required_with(data,field,*others):
    if not isinstance(data,Mapping) or not others: raise ValueError('Invalid dependency')
    return not any(present(data,k) for k in others) or present(data,field)

def required_with_all(data,field,*others):
    if not isinstance(data,Mapping) or not others: raise ValueError('Invalid dependency')
    return not all(present(data,k) for k in others) or present(data,field)

def required_without(data,field,*others):
    if not isinstance(data,Mapping) or not others: raise ValueError('Invalid dependency')
    return all(present(data,k) for k in others) or present(data,field)

def required_without_all(data,field,*others):
    if not isinstance(data,Mapping) or not others: raise ValueError('Invalid dependency')
    return any(present(data,k) for k in others) or present(data,field)

def prohibited_unless(data,field,trigger,expected):
    if not isinstance(data,Mapping): raise TypeError('Expected mapping')
    return field not in data or trigger in data and data[trigger]==expected

def same_field(data,field,other):
    if not isinstance(data,Mapping): raise TypeError('Expected mapping')
    return field in data and other in data and type(data[field]) is type(data[other]) and data[field]==data[other]

def different_field(data,field,other):
    if not isinstance(data,Mapping): raise TypeError('Expected mapping')
    return field in data and other in data and not same_field(data,field,other)

def confirmed_field(data,field,*,suffix='_confirmation'):
    if not isinstance(field,str) or not isinstance(suffix,str) or not suffix: raise ValueError('Invalid field')
    return same_field(data,field,field+suffix)
