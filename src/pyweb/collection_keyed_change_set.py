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

def change_set_created_ids(changes):
    change_set_counts(changes)
    return tuple(changes['created'])

def change_set_updated_ids(changes):
    change_set_counts(changes)
    return tuple(row['identity'] for row in changes['updated'])

def change_set_deleted_ids(changes):
    change_set_counts(changes)
    return tuple(changes['deleted'])

def change_set_unchanged_ids(changes):
    change_set_counts(changes)
    return tuple(changes['unchanged'])

def change_set_require_no_creates(changes):
    if change_set_counts(changes)['created']: raise ValueError('Creation forbidden')
    return changes

def change_set_require_no_updates(changes):
    if change_set_counts(changes)['updated']: raise ValueError('Update forbidden')
    return changes

def change_set_require_actions(changes,allowed):
    if not isinstance(allowed,(list,tuple,set,frozenset)) or not set(allowed)<={'created','updated','deleted'}: raise ValueError('Invalid actions')
    counts=change_set_counts(changes)
    if any(counts[k] and k not in allowed for k in ('created','updated','deleted')): raise ValueError('Change action forbidden')
    return changes

def change_set_require_fields(changes,allowed):
    if not isinstance(allowed,(list,tuple,set,frozenset)) or any(not isinstance(f,str) for f in allowed): raise ValueError('Invalid fields')
    if set(change_set_field_counts(changes))-set(allowed): raise ValueError('Change field forbidden')
    return changes

def change_set_require_action_budgets(changes,**limits):
    counts=change_set_counts(changes)
    if any(k not in ('created','updated','deleted') or type(v) is not int or v<0 for k,v in limits.items()): raise ValueError('Invalid action budgets')
    if any(counts[k]>v for k,v in limits.items()): raise ValueError('Action budget exceeded')
    return changes

def change_set_action_for(changes,identity):
    change_set_counts(changes)
    for action,rows in changes.items():
        if any((row['identity'] if action=='updated' else row)==identity for row in rows): return action
    return None


def keyed_merge_conflicts(base, local, remote, *, identity, fields, maximum=1000):
    """Report overlapping divergent edits without modifying records.

    Concurrent identical edits are compatible; delete-versus-update and
    divergent concurrent creations are conflicts.
    """
    if type(maximum) is not int or not 1 <= maximum <= 10000:
        raise ValueError("Invalid record limit")
    if isinstance(fields,(str,bytes)):
        raise ValueError("Expected comparison fields")
    fields=tuple(islice(fields,101))
    sources=[list(islice(source,maximum+1)) for source in (base,local,remote)]
    if any(len(rows)>maximum for rows in sources):
        raise ValueError("Record limit exceeded")
    for rows in sources:
        keyed_changes([],rows,identity=identity,fields=fields,maximum=maximum)
        if len({row[identity] for row in rows})!=len(rows):
            raise ValueError("Duplicate record identity")
    a,b,c=({row[identity]:row for row in rows} for rows in sources)
    conflicts=[]
    for key in dict.fromkeys((*a,*b,*c)):
        before,left,right=a.get(key),b.get(key),c.get(key)
        if before is None:
            if left is not None and right is not None:
                changed=tuple(f for f in fields if left[f]!=right[f])
                if changed:conflicts.append({"identity":key,"kind":"create_create","fields":changed})
        elif left is None or right is None:
            survivor=right if left is None else left
            if survivor is not None:
                changed=tuple(f for f in fields if survivor[f]!=before[f])
                if changed:conflicts.append({"identity":key,"kind":"delete_update","fields":changed})
        else:
            changed=tuple(f for f in fields if left[f]!=before[f] and right[f]!=before[f] and left[f]!=right[f])
            if changed:conflicts.append({"identity":key,"kind":"update_update","fields":changed})
    return {"conflicts":conflicts,"compatible":not conflicts}
