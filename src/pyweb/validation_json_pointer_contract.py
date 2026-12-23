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

def pointer_uri_fragment(pointer):
    from urllib.parse import quote
    pointer_checked(pointer)
    return "#"+quote(pointer,safe="/~")

def pointer_from_fragment(fragment):
    from urllib.parse import unquote
    if not isinstance(fragment,str) or not fragment.startswith("#") or len(fragment)>16384 or re.search(r"%(?![0-9A-Fa-f]{2})",fragment):
        raise ValueError("Invalid URI fragment")
    pointer=unquote(fragment[1:],encoding="utf-8",errors="strict")
    pointer_checked(pointer)
    return pointer

def relative_pointer_parse(relative):
    if not isinstance(relative,str) or len(relative)>4096:
        raise ValueError("Invalid relative pointer")
    match=re.fullmatch(r"(0|[1-9][0-9]{0,2})(#|/.*|)",relative,flags=re.DOTALL)
    if not match:
        raise ValueError("Invalid relative pointer")
    up=int(match.group(1));suffix=match.group(2)
    if suffix!="#":
        pointer_checked(suffix)
    return up,suffix

def relative_pointer_absolute(base,relative):
    tokens=pointer_checked(base)
    up,suffix=relative_pointer_parse(relative)
    if up>len(tokens) or suffix=="#":
        raise ValueError("Not an absolute value pointer")
    return pointer_build(tokens[:len(tokens)-up])+suffix

def relative_pointer_resolve(data,base,relative):
    tokens=pointer_checked(base)
    pointer_resolve(data,base)
    up,suffix=relative_pointer_parse(relative)
    if up>len(tokens):
        raise ValueError("Relative pointer exceeds root")
    if suffix=="#":
        location=tokens[:len(tokens)-up]
        if not location:
            raise ValueError("Root has no key")
        parent=pointer_resolve(data,pointer_build(location[:-1]))
        return _index(location[-1]) if isinstance(parent,list) else location[-1]
    return pointer_detached(data,relative_pointer_absolute(base,relative))

def pointer_common_ancestor(*pointers):
    if not pointers or len(pointers)>1000:
        raise ValueError("Invalid pointer inventory")
    rows=[pointer_checked(p) for p in pointers]
    common=[]
    for values in zip(*rows):
        if len(set(values))!=1:
            break
        common.append(values[0])
    return pointer_build(common)

def pointer_children(data,pointer=""):
    value=pointer_resolve(data,pointer)
    if isinstance(value,dict):
        if any(not isinstance(k,str) for k in value):
            raise ValueError("JSON keys must be strings")
        keys=value.keys()
    elif isinstance(value,list):
        keys=map(str,range(len(value)))
    else:
        return ()
    if len(value)>10000:
        raise ValueError("Child budget exceeded")
    return tuple(pointer_join(pointer,k) for k in keys)

def pointer_walk(data,pointer="",*,maximum_nodes=1000,maximum_depth=64):
    if type(maximum_nodes) is not int or not 1<=maximum_nodes<=10000 or type(maximum_depth) is not int or not 0<=maximum_depth<=64:
        raise ValueError("Invalid traversal budget")
    pointer_checked(pointer)
    stack=[(pointer,0)];seen=0
    while stack:
        path,depth=stack.pop()
        seen+=1
        if seen>maximum_nodes:
            raise ValueError("Node budget exceeded")
        yield path
        children=pointer_children(data,path)
        if children and depth>=maximum_depth:
            raise ValueError("Depth budget exceeded")
        stack.extend((c,depth+1) for c in reversed(children))

def pointer_leaf_inventory(data,pointer="",**limits):
    return tuple(path for path in pointer_walk(data,pointer,**limits) if not pointer_children(data,path))

def pointer_require_paths(data,pointers):
    if not isinstance(pointers,(list,tuple)) or not 1<=len(pointers)<=1000:
        raise ValueError("Invalid required pointers")
    for pointer in pointers:
        pointer_checked(pointer)
        pointer_resolve(data,pointer)
    return tuple(pointers)
