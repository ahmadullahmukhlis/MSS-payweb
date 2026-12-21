from copy import deepcopy
from collections.abc import Mapping
class AttributeChanges:
    def __init__(self,original):
        if not isinstance(original,Mapping): raise TypeError("Expected mapping")
        self._original=deepcopy(dict(original))
    def dirty(self,current):
        if not isinstance(current,Mapping): raise TypeError("Expected mapping")
        return {k:deepcopy(v) for k,v in current.items() if k not in self._original or v!=self._original[k]}
    def removed(self,current):
        return tuple(k for k in self._original if k not in current)
    def changed(self,current):
        return bool(self.dirty(current) or self.removed(current))
    def sync(self,current):
        if not isinstance(current,Mapping): raise TypeError("Expected mapping")
        self._original=deepcopy(dict(current))


def original_attributes(changes):
    if not isinstance(changes,AttributeChanges): raise TypeError('Expected tracker')
    return deepcopy(changes._original)


def attribute_original(changes,key,default=None):
    return original_attributes(changes).get(key,default)


def attribute_delta(changes,current):
    return {'updated':changes.dirty(current),'removed':changes.removed(current)}


def attribute_changed_keys(changes,current):
    row=attribute_delta(changes,current)
    return tuple(dict.fromkeys((*row['updated'],*row['removed'])))


def attribute_is_dirty(changes,current,*keys):
    rows=set(attribute_changed_keys(changes,current))
    return bool(rows.intersection(keys)) if keys else bool(rows)


def restore_attributes(changes,current,keys=None):
    if not isinstance(current,Mapping): raise TypeError('Expected mapping')
    original=original_attributes(changes)
    if keys is None: return original
    if not isinstance(keys,(tuple,list)) or len(keys)>1000: raise ValueError('Invalid selection')
    result=deepcopy(dict(current))
    for k in keys:
        if k in original: result[k]=original[k]
        else: result.pop(k,None)
    return result


def sync_attribute_subset(changes,current,keys):
    if not isinstance(current,Mapping) or not isinstance(keys,(list,tuple)) or len(keys)>1000: raise ValueError('Invalid selection')
    rows=original_attributes(changes)
    for k in keys:
        if k in current: rows[k]=current[k]
        else: rows.pop(k,None)
    changes.sync(rows)
    return changes


def attribute_change_report(changes,current):
    delta=attribute_delta(changes,current)
    return {'changed':bool(delta['updated'] or delta['removed']),'updated':tuple(delta['updated']),'removed':delta['removed']}


def attribute_change_guard(changes,current,allowed):
    if not isinstance(allowed,(list,tuple,set,frozenset)): raise ValueError('Invalid allowed fields')
    if not set(attribute_changed_keys(changes,current))<=set(allowed): raise PermissionError('Unexpected attribute changes')
    return attribute_delta(changes,current)


def attribute_tracker_for_model(model,fields):
    from sqlalchemy import inspect
    mapper=inspect(type(model))
    if not isinstance(fields,(list,tuple)) or not 1<=len(fields)<=100 or not set(fields)<=set(mapper.column_attrs.keys()): raise ValueError('Invalid fields')
    return AttributeChanges({k:getattr(model,k) for k in fields})
