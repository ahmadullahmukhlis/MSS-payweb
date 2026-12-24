from copy import deepcopy
from itertools import islice
import json
from .validation_json_pointer_contract import pointer_checked,pointer_add,pointer_remove,pointer_replace,pointer_detached,pointer_is_ancestor
from .orm_tools import sync_call
from .storage_atomic_json_document import document_bytes,document_decode
from .validation_json_pointer_contract import pointer_parent,pointer_resolve


def patch_budget(value,maximum):
    if type(maximum) is not int or not 1<=maximum<=16777216:raise ValueError('Invalid document budget')
    return document_decode(document_bytes(value,maximum=maximum),maximum=maximum)

def patch_operation(row):
    if not isinstance(row,dict) or row.get('op') not in ('add','remove','replace','move','copy','test'):raise ValueError('Invalid patch operation')
    action=row['op'];keys={'op','path'}|({'value'} if action in ('add','replace','test') else {'from'} if action in ('copy','move') else set())
    if set(row)!=keys:raise ValueError('Invalid operation fields')
    pointer_checked(row['path'])
    if 'from' in row:pointer_checked(row['from'])
    return deepcopy(row)

def patch_document(operations,*,maximum=100,max_bytes=1048576):
    if type(maximum) is not int or not 1<=maximum<=1000 or not isinstance(operations,(list,tuple)) or len(operations)>maximum:raise ValueError('Invalid patch document')
    return tuple(patch_operation(row) for row in patch_budget(operations,max_bytes))

def patch_accesses(row):
    row=patch_operation(row);action=row['op'];reads=[];writes=[]
    if action=='test':reads.append(row['path'])
    else:writes.append(row['path'])
    if action in ('copy','move'):reads.append(row['from'])
    if action=='move':writes.append(row['from'])
    return {'reads':tuple(reads),'writes':tuple(writes)}

def patch_require_access(rows,*,readable,writable):
    if not isinstance(readable,(list,tuple,set,frozenset)) or not isinstance(writable,(list,tuple,set,frozenset)) or len(readable)>1000 or len(writable)>1000:raise ValueError('Invalid patch policy')
    for path in (*readable,*writable):pointer_checked(path)
    for row in rows:
        access=patch_accesses(row)
        if not set(access['reads'])<=set(readable) or not set(access['writes'])<=set(writable):raise PermissionError('Patch denied')
    return rows

def json_equal(left,right):
    if isinstance(left,bool) or isinstance(right,bool):return type(left) is type(right) and left==right
    if isinstance(left,dict) and isinstance(right,dict):return left.keys()==right.keys() and all(json_equal(left[k],right[k]) for k in left)
    if isinstance(left,list) and isinstance(right,list):return len(left)==len(right) and all(json_equal(a,b) for a,b in zip(left,right))
    if type(left) in (int,float) and type(right) in (int,float):return left==right
    return type(left) is type(right) and left==right

def patch_apply_one(data,row):
    row=patch_operation(row);path=row['path'];action=row['op']
    if action=='add':return pointer_add(data,path,row['value'])
    if action=='remove':return pointer_remove(data,path)
    if action=='replace':return pointer_replace(data,path,row['value'])
    if action=='test':
        if not json_equal(pointer_detached(data,path),row['value']):raise ValueError('Patch test failed')
        return data
    source=row['from'];value=pointer_detached(data,source)
    if action=='move':
        if source==path:return data
        if pointer_is_ancestor(source,path):raise ValueError('Cannot move into descendant')
        data=pointer_remove(data,source)
    return pointer_add(data,path,value)

def _structural_paths(data,row):
    """Array insertion/removal shifts sibling positions, so require parent write."""
    action=row['op']
    paths=[]
    if action=='move' and row['from']==row['path']:return ()
    if action=='move':
        paths.append(row['from'])
        # Destination is interpreted after the source is removed.
        source_parent=pointer_parent(row['from'])
        required=[]
        if source_parent is not None and isinstance(pointer_resolve(data,source_parent),list):
            required.append(source_parent)
        data=pointer_remove(data,row['from'])
        paths=[row['path']]
    else:
        required=[]
        if action in ('add','remove','copy'):paths.append(row['path'])
    for path in paths:
        parent=pointer_parent(path)
        if parent is not None and isinstance(pointer_resolve(data,parent),list):
            required.append(parent)
    return tuple(dict.fromkeys(required))

def _apply_rows(data,rows,*,writable,max_bytes,structural_arrays,authorize_parent=None):
    if type(structural_arrays) is not bool:raise ValueError('Invalid array policy')
    result=patch_budget(data,max_bytes)
    for row in rows:
        if structural_arrays:
            for parent in _structural_paths(result,row):
                if parent not in writable or (authorize_parent is not None and not authorize_parent(parent)):
                    raise PermissionError('Structural array write denied')
        result=patch_budget(patch_apply_one(result,row),max_bytes)
    return result

def apply_json_patch(data,operations,*,readable,writable,maximum=100,max_bytes=1048576,structural_arrays=False):
    rows=patch_document(operations,maximum=maximum,max_bytes=max_bytes)
    patch_require_access(rows,readable=readable,writable=writable)
    return _apply_rows(data,rows,writable=frozenset(writable),max_bytes=max_bytes,structural_arrays=structural_arrays)

def authorized_json_patch(data,operations,*,actor,authorize,readable,writable,maximum=100,max_bytes=1048576,structural_arrays=False):
    rows=patch_document(operations,maximum=maximum,max_bytes=max_bytes)
    patch_require_access(rows,readable=readable,writable=writable)
    writable=frozenset(writable)
    result=patch_budget(data,max_bytes)
    if actor is None or not callable(authorize):raise PermissionError('Patch denied')
    for row in rows:
        for mode,paths in patch_accesses(row).items():
            if any(sync_call(authorize,actor,mode,path) is not True for path in paths):raise PermissionError('Patch denied')
    return _apply_rows(result,rows,writable=writable,max_bytes=max_bytes,structural_arrays=structural_arrays,
        authorize_parent=lambda path:sync_call(authorize,actor,'writes',path) is True)

def patch_response(data,operations,**options):
    from starlette.responses import JSONResponse
    result=apply_json_patch(data,operations,**options)
    return JSONResponse(result,headers={'Cache-Control':'no-store'})
