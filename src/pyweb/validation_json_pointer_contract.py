import re
from collections.abc import Mapping

def _index(token):
    if not re.fullmatch(r'0|[1-9][0-9]*',token): raise ValueError('Invalid array index')
    return int(token)

def pointer_escape(token):
    return token.replace('~','~0').replace('/','~1')


def pointer_unescape(token):
    if re.search(r'~(?![01])',token): raise ValueError('Invalid escape')
    return token.replace('~1','/').replace('~0','~')


def pointer_tokens(pointer):
    if pointer=='': return []
    if not pointer.startswith('/'): raise ValueError('Invalid pointer')
    return [pointer_unescape(t) for t in pointer[1:].split('/')]


def pointer_build(tokens):
    return ''.join('/'+pointer_escape(t) for t in tokens)


def pointer_resolve(data,pointer):
    for token in pointer_tokens(pointer):
        if isinstance(data,Mapping): data=data[token]
        elif isinstance(data,list): data=data[_index(token)]
        else: raise KeyError(token)
    return data


def pointer_exists(data,pointer):
    try: pointer_resolve(data,pointer)
    except (KeyError,IndexError): return False
    return True


def pointer_parent(pointer):
    tokens=pointer_tokens(pointer)
    return pointer_build(tokens[:-1]) if tokens else None


def pointer_leaf(pointer):
    tokens=pointer_tokens(pointer)
    return tokens[-1] if tokens else None


def pointer_is_ancestor(parent,child):
    p,c=pointer_tokens(parent),pointer_tokens(child)
    return len(p)<len(c) and c[:len(p)]==p


def pointer_join(pointer,*tokens):
    return pointer_build(pointer_tokens(pointer)+list(tokens))

def pointer_checked(pointer,*,maximum_depth=64):
    if not isinstance(pointer,str) or len(pointer)>4096 or type(maximum_depth) is not int or not 0<=maximum_depth<=256: raise ValueError("Invalid pointer")
    tokens=pointer_tokens(pointer)
    if len(tokens)>maximum_depth: raise ValueError("Pointer depth exceeded")
    return tuple(tokens)

def pointer_detached(data,pointer):
    from copy import deepcopy
    pointer_checked(pointer)
    return deepcopy(pointer_resolve(data,pointer))

def pointer_replace(data,pointer,value):
    from copy import deepcopy
    tokens=pointer_checked(pointer)
    if not tokens: return deepcopy(value)
    result=deepcopy(data);parent=pointer_resolve(result,pointer_build(tokens[:-1]));key=tokens[-1]
    if isinstance(parent,dict):
        if key not in parent: raise KeyError(key)
        parent[key]=deepcopy(value)
    elif isinstance(parent,list): parent[_index(key)]=deepcopy(value)
    else: raise TypeError("Expected JSON container")
    return result

def pointer_add(data,pointer,value):
    from copy import deepcopy
    tokens=pointer_checked(pointer)
    if not tokens: return deepcopy(value)
    result=deepcopy(data);parent=pointer_resolve(result,pointer_build(tokens[:-1]));key=tokens[-1]
    if isinstance(parent,dict): parent[key]=deepcopy(value)
    elif isinstance(parent,list):
        index=len(parent) if key=="-" else _index(key)
        if index>len(parent): raise IndexError(index)
        parent.insert(index,deepcopy(value))
    else: raise TypeError("Expected JSON container")
    return result

def pointer_remove(data,pointer):
    from copy import deepcopy
    tokens=pointer_checked(pointer)
    if not tokens: raise ValueError("Cannot remove root")
    result=deepcopy(data);parent=pointer_resolve(result,pointer_build(tokens[:-1]));key=tokens[-1]
    if isinstance(parent,dict): del parent[key]
    elif isinstance(parent,list): del parent[_index(key)]
    else: raise TypeError("Expected JSON container")
    return result

def pointer_copy(data,source,target):
    return pointer_add(data,target,pointer_detached(data,source))

def pointer_move(data,source,target):
    pointer_checked(source);pointer_checked(target)
    if source==target: return pointer_detached(data,"")
    if pointer_is_ancestor(source,target): raise ValueError("Cannot move into descendant")
    value=pointer_detached(data,source)
    return pointer_add(pointer_remove(data,source),target,value)

def pointer_test(data,pointer,expected):
    from .json_serialization import json_equal
    return json_equal(pointer_detached(data,pointer),expected)

def pointer_select(data,pointers,*,maximum=100):
    from itertools import islice
    if isinstance(pointers,(str,bytes)) or type(maximum) is not int or not 1<=maximum<=1000: raise ValueError("Invalid selection")
    rows=tuple(islice(pointers,maximum+1))
    if len(rows)>maximum or len(set(rows))!=len(rows): raise ValueError("Invalid pointers")
    return {p:pointer_detached(data,p) for p in rows}

def pointer_authorized_select(data,pointers,*,actor,authorize):
    from .orm_tools import sync_call
    if not isinstance(pointers,(tuple,list)) or len(pointers)>100 or actor is None or not callable(authorize): raise PermissionError("Selection denied")
    for p in pointers:
        pointer_checked(p)
        if sync_call(authorize,actor,p) is not True: raise PermissionError("Selection denied")
    return pointer_select(data,pointers)
