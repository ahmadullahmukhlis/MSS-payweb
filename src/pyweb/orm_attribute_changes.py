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

def attribute_patch(changes,current):
    original=original_attributes(changes)
    if not isinstance(current,Mapping):raise TypeError('Expected mapping')
    rows={}
    for key in dict.fromkeys((*original,*current)):
        if key not in original or key not in current or type(original[key]) is not type(current[key]) or original[key]!=current[key]:rows[key]={'before_present':key in original,'after_present':key in current,'before':deepcopy(original.get(key)),'after':deepcopy(current.get(key))}
    return rows

def validate_attribute_patch(patch):
    if not isinstance(patch,Mapping) or len(patch)>1000:raise ValueError('Invalid patch')
    for key,row in patch.items():
        if not isinstance(key,str) or not key or not isinstance(row,dict) or set(row)!={'before_present','after_present','before','after'} or any(type(row[k]) is not bool for k in ('before_present','after_present')) or not row['before_present'] and row['before'] is not None or not row['after_present'] and row['after'] is not None or not row['before_present'] and not row['after_present']:raise ValueError('Invalid patch entry')
    return deepcopy(dict(patch))

def attribute_patch_conflicts(current,patch):
    if not isinstance(current,Mapping):raise TypeError('Expected mapping')
    rows=validate_attribute_patch(patch)
    return tuple(k for k,v in rows.items() if (k in current)!=v['before_present'] or k in current and (type(current[k]) is not type(v['before']) or current[k]!=v['before']))

def apply_attribute_patch(current,patch):
    rows=validate_attribute_patch(patch)
    if attribute_patch_conflicts(current,rows):raise ValueError('Attribute state changed')
    result=deepcopy(dict(current))
    for key,row in rows.items():
        if row['after_present']:result[key]=deepcopy(row['after'])
        else:result.pop(key,None)
    return result

def reverse_attribute_patch(patch):
    return {k:{'before_present':v['after_present'],'after_present':v['before_present'],'before':v['after'],'after':v['before']} for k,v in validate_attribute_patch(patch).items()}

def select_attribute_patch(patch,keys):
    rows=validate_attribute_patch(patch)
    if not isinstance(keys,(tuple,list)) or len(set(keys))!=len(keys) or not set(keys)<=rows.keys():raise ValueError('Invalid patch selection')
    return {k:rows[k] for k in keys}

def authorize_attribute_patch(patch,*,actor,authorize):
    from .orm_tools import sync_call
    rows=validate_attribute_patch(patch)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,key,deepcopy(row)) is not True for key,row in rows.items()):raise PermissionError('Attribute change denied')
    return rows

def apply_authorized_patch(current,patch,*,actor,authorize):
    return apply_attribute_patch(current,authorize_attribute_patch(patch,actor=actor,authorize=authorize))

def attribute_patch_summary(patch):
    rows=validate_attribute_patch(patch)
    return {'added':tuple(k for k,v in rows.items() if not v['before_present']),'removed':tuple(k for k,v in rows.items() if not v['after_present']),'updated':tuple(k for k,v in rows.items() if v['before_present'] and v['after_present'])}

def attribute_commit_patch(changes,current,patch):
    expected=apply_attribute_patch(original_attributes(changes),patch)
    if attribute_patch(AttributeChanges(expected),current):raise ValueError('Current state does not match patch')
    changes.sync(expected)
    return changes


async def async_apply_authorized_patch(current,patch,*,actor,authorize):
    """Authorize a validated snapshot of every patch entry before application."""
    from inspect import isawaitable
    rows=validate_attribute_patch(patch)
    if actor is None or not callable(authorize):
        raise PermissionError("Attribute change denied")
    for key,row in rows.items():
        decision=authorize(actor,key,deepcopy(row))
        if isawaitable(decision):decision=await decision
        if decision is not True:raise PermissionError("Attribute change denied")
    return apply_attribute_patch(current,rows)


def compose_attribute_patches(first,second):
    """Combine consecutive changes, rejecting inconsistent intermediate states."""
    a,b=map(validate_attribute_patch,(first,second))
    result={}
    for key in dict.fromkeys((*a,*b)):
        if key in a and key in b:
            left,right=a[key],b[key]
            if left["after_present"]!=right["before_present"] or type(left["after"]) is not type(right["before"]) or left["after"]!=right["before"]:
                raise ValueError("Incompatible patch sequence")
            row={"before_present":left["before_present"],"before":left["before"],
                 "after_present":right["after_present"],"after":right["after"]}
        else:row=a[key] if key in a else b[key]
        if row["before_present"]!=row["after_present"] or type(row["before"]) is not type(row["after"]) or row["before"]!=row["after"]:
            result[key]=row
    return validate_attribute_patch(result)
