from difflib import SequenceMatcher

def sequence_changes(a,b):
    return SequenceMatcher(None,a,b,autojunk=False).get_opcodes()


def sequence_similarity(a,b):
    return SequenceMatcher(None,a,b,autojunk=False).ratio()


def sequence_insertions(a,b):
    return [list(b[j:k]) for tag,_,__,j,k in sequence_changes(a,b) if tag=='insert']


def sequence_deletions(a,b):
    return [list(a[i:j]) for tag,i,j,_,__ in sequence_changes(a,b) if tag=='delete']


def sequence_replacements(a,b):
    return [(list(a[i:j]),list(b[k:l])) for tag,i,j,k,l in sequence_changes(a,b) if tag=='replace']


def sequence_equal_blocks(a,b):
    return [list(a[i:j]) for tag,i,j,_,__ in sequence_changes(a,b) if tag=='equal']


def sequence_changed(a,b):
    return any(tag!='equal' for tag,*_ in sequence_changes(a,b))


def sequence_edit_span(a,b):
    return sum(max(j-i,l-k) for tag,i,j,k,l in sequence_changes(a,b) if tag!='equal')


def sequence_common_count(a,b):
    return sum(len(block) for block in sequence_equal_blocks(a,b))


def sequence_apply(a,b):
    return [value for tag,i,j,k,l in sequence_changes(a,b) for value in (a[i:j] if tag=='equal' else b[k:l] if tag!='delete' else [])]

def sequence_patch(before,after,*,maximum=1000):
    from copy import deepcopy
    if type(maximum) is not int or not 1<=maximum<=2000 or not isinstance(before,(list,tuple)) or not isinstance(after,(list,tuple)) or max(len(before),len(after))>maximum: raise ValueError("Invalid sequence budget")
    return tuple({"start":i,"end":j,"old":deepcopy(list(before[i:j])),"new":deepcopy(list(after[k:l]))} for tag,i,j,k,l in sequence_changes(before,after) if tag!="equal")

def validate_sequence_patch(before,patch,*,maximum=2000):
    if type(maximum) is not int or not 1<=maximum<=4000 or not isinstance(before,(list,tuple)) or len(before)>maximum or not isinstance(patch,(list,tuple)) or len(patch)>maximum: raise ValueError("Invalid patch")
    position=0;size=len(before)
    for row in patch:
        if not isinstance(row,dict) or set(row)!={"start","end","old","new"}: raise ValueError("Invalid operation")
        a,b=row["start"],row["end"]
        if type(a) is not int or type(b) is not int or not position<=a<=b<=len(before) or not isinstance(row["old"],list) or not isinstance(row["new"],list) or list(before[a:b])!=row["old"]: raise ValueError("Patch precondition failed")
        position=b;size+=len(row["new"])-(b-a)
        if size>maximum: raise ValueError("Patch output exceeds budget")
    return size

def apply_sequence_patch(before,patch,**options):
    from copy import deepcopy
    validate_sequence_patch(before,patch,**options)
    result=[];position=0
    for row in patch:
        result.extend(before[position:row["start"]]);result.extend(row["new"]);position=row["end"]
    return deepcopy(result+list(before[position:]))

def invert_sequence_patch(before,patch,**options):
    after=apply_sequence_patch(before,patch,**options)
    return sequence_patch(after,before)

def compose_sequence_patches(before,first,second):
    return sequence_patch(before,apply_sequence_patch(apply_sequence_patch(before,first),second))

def sequence_patch_summary(before,patch):
    validate_sequence_patch(before,patch)
    return {"operations":len(patch),"removed":sum(len(r["old"]) for r in patch),"inserted":sum(len(r["new"]) for r in patch)}

def sequence_patch_conflicts(before,patch):
    try: validate_sequence_patch(before,patch)
    except ValueError: return True
    return False

def sequence_patch_require_limit(before,patch,*,maximum_changes):
    if type(maximum_changes) is not int or maximum_changes<0: raise ValueError("Invalid change limit")
    report=sequence_patch_summary(before,patch)
    if report["removed"]+report["inserted"]>maximum_changes: raise ValueError("Too many changes")
    return report

def sequence_patch_digest(before,patch):
    import json,hashlib
    validate_sequence_patch(before,patch)
    return hashlib.sha256(json.dumps(patch,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()

def sequence_apply_verified(before,patch,digest):
    import hmac
    if not isinstance(digest,str) or not hmac.compare_digest(sequence_patch_digest(before,patch),digest): raise ValueError("Patch digest mismatch")
    return apply_sequence_patch(before,patch)


def sequence_bound_patch_digest(before,patch):
    """Hash the base sequence and validated patch, including untouched values."""
    import hashlib,json
    validate_sequence_patch(before,patch)
    data=json.dumps({"version":1,"before":before,"patch":patch},sort_keys=True,
                    separators=(",",":"),allow_nan=False).encode("utf-8")
    if len(data)>4*1024*1024:
        raise ValueError("Patch document budget exceeded")
    return hashlib.sha256(data).hexdigest()


def sequence_apply_bound_patch(before,patch,digest):
    """Reject a patch whose full base snapshot or operations have changed."""
    import hmac,re
    if not isinstance(digest,str) or not re.fullmatch(r"[a-f0-9]{64}",digest):
        raise ValueError("Invalid patch digest")
    if not hmac.compare_digest(sequence_bound_patch_digest(before,patch),digest):
        raise ValueError("Base snapshot or patch mismatch")
    return apply_sequence_patch(before,patch)
