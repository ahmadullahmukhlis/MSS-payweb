"""Classify create/update/delete/unchanged records without modifying inputs."""
from collections.abc import Mapping
from itertools import islice
from .collection_analysis import index_by

def keyed_changes(before, after, *, identity, fields, maximum=1000):
    if type(maximum) is not int or not 1 <= maximum <= 10000:
        raise ValueError("Invalid record limit")
    if not isinstance(identity,str) or not identity:
        raise ValueError("Invalid identity field")
    fields=tuple(islice(fields,101))
    if not fields or len(fields)>100 or any(not isinstance(f,str) or not f or f==identity for f in fields) or len(set(fields))!=len(fields):
        raise ValueError("Invalid comparison fields")
    def inventory(source):
        rows=list(islice(source,maximum+1))
        if len(rows)>maximum:
            raise ValueError("Record limit exceeded")
        for row in rows:
            if not isinstance(row,Mapping) or type(row.get(identity)) not in (str,int) or row[identity]=="" or any(f not in row for f in fields):
                raise ValueError("Invalid comparison record")
        return index_by(rows,lambda r:r[identity])
    left,right=inventory(before),inventory(after)
    result={"created":[],"deleted":[],"updated":[],"unchanged":[]}
    for key in left:
        if key not in right:
            result["deleted"].append(key)
            continue
        changed=tuple(f for f in fields if left[key][f]!=right[key][f])
        if changed:
            result["updated"].append({"identity":key,"fields":changed})
        else:
            result["unchanged"].append(key)
    result["created"]=[key for key in right if key not in left]
    return result


def change_set_counts(changes):
    if not isinstance(changes,Mapping) or set(changes)!={'created','deleted','updated','unchanged'}: raise ValueError('Invalid change set')
    return {k:len(v) for k,v in changes.items()}


def change_set_dirty(changes):
    counts=change_set_counts(changes)
    return bool(counts['created'] or counts['updated'] or counts['deleted'])


def change_set_affected(changes):
    change_set_counts(changes)
    return tuple((*changes['created'],*(v['identity'] for v in changes['updated']),*changes['deleted']))


def change_set_field_counts(changes):
    from collections import Counter
    change_set_counts(changes)
    return dict(Counter(k for row in changes['updated'] for k in row['fields']))


def change_set_require_no_deletes(changes):
    if change_set_counts(changes)['deleted']: raise ValueError('Deletion forbidden')
    return changes


def change_set_require_budget(changes,maximum):
    if type(maximum) is not int or maximum<0: raise ValueError('Invalid budget')
    if len(change_set_affected(changes))>maximum: raise ValueError('Change budget exceeded')
    return changes


def change_set_report(before,after,**policy):
    changes=keyed_changes(before,after,**policy)
    return {'changes':changes,'counts':change_set_counts(changes),'dirty':change_set_dirty(changes)}


def change_set_authorize(changes,actor,authorize):
    from .orm_tools import sync_call
    change_set_counts(changes)
    if actor is None or not callable(authorize): raise PermissionError('Change denied')
    for action in ('created','deleted','updated'):
        for row in changes[action]:
            key=row['identity'] if action=='updated' else row
            if sync_call(authorize,actor,action,key) is not True: raise PermissionError('Change denied')
    return changes


def change_set_update_fields(changes,identity):
    change_set_counts(changes)
    return next((v['fields'] for v in changes['updated'] if v['identity']==identity),())


def change_set_select(changes,identities):
    change_set_counts(changes);wanted=set(identities)
    return {k:[v for v in rows if (v['identity'] if k=='updated' else v) in wanted] for k,rows in changes.items()}
