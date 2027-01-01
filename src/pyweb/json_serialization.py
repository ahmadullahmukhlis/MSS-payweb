from datetime import date,datetime,timezone
from decimal import Decimal
from enum import Enum
from uuid import UUID
import json,base64,hashlib
def json_default(value):
    if isinstance(value,Decimal):
        if not value.is_finite():raise ValueError("Nonfinite decimal")
        return str(value)
    if isinstance(value,(date,datetime)):return value.isoformat()
    if isinstance(value,UUID):return str(value)
    if isinstance(value,Enum):return value.value
    raise TypeError("Unsupported JSON type")
def dumps(value):return json.dumps(value,default=json_default,allow_nan=False,ensure_ascii=False,separators=(",",":"))
def _reject(value):raise ValueError("Invalid JSON constant")
def _finite_float(value):
    import math
    number=float(value)
    if not math.isfinite(number):raise ValueError("Nonfinite JSON number")
    return number

def loads(value):return json.loads(value,parse_constant=_reject,parse_float=_finite_float)
def canonical_json(value):return json.dumps(value,default=json_default,allow_nan=False,ensure_ascii=False,sort_keys=True,separators=(",",":"))
def json_digest(value):return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()
def pretty_json(value):return json.dumps(value,default=json_default,allow_nan=False,ensure_ascii=False,indent=2)
def json_clone(value):return loads(dumps(value))
def json_equal(a,b):return canonical_json(a)==canonical_json(b)
def json_lines(values):return "".join(dumps(v)+"\n" for v in values)
def parse_lines(text):return [loads(line) for line in text.split('\n') if line.strip()]
def encode_binary(value):return base64.b64encode(value).decode("ascii")
def decode_binary(value):return base64.b64decode(value,validate=True)


def _unique_pairs(pairs):
    result={}
    for key,value in pairs:
        if key in result:raise ValueError("Duplicate JSON key")
        result[key]=value
    return result

def strict_loads(value,*,max_bytes=1048576,max_depth=64,max_nodes=None):
    import math
    if type(max_bytes) is not int or max_bytes<1 or type(max_depth) is not int or not 1<=max_depth<=128:
        raise ValueError("Invalid JSON budget")
    if max_nodes is not None and (type(max_nodes) is not int or max_nodes<1):raise ValueError("Invalid JSON node budget")
    if isinstance(value,bytes):
        if len(value)>max_bytes:raise ValueError("JSON exceeds byte budget")
        value=value.decode("utf-8")
    if not isinstance(value,str) or len(value.encode("utf-8"))>max_bytes:raise ValueError("JSON exceeds byte budget")
    try:result=json.loads(value,object_pairs_hook=_unique_pairs,parse_constant=_reject,parse_float=_finite_float)
    except RecursionError:raise ValueError("JSON exceeds depth budget") from None
    stack=[(result,0)]
    seen=0
    while stack:
        item,depth=stack.pop()
        seen+=1
        if max_nodes is not None:
            if seen>max_nodes or (isinstance(item,(dict,list)) and len(item)>max_nodes-seen-len(stack)):
                raise ValueError("JSON exceeds node budget")
        if depth>max_depth:raise ValueError("JSON exceeds depth budget")
        if isinstance(item,float) and not math.isfinite(item):raise ValueError("Nonfinite JSON number")
        if isinstance(item,str):item.encode("utf-8")
        if isinstance(item,dict):
            for key,child in item.items():
                key.encode("utf-8")
                stack.append((child,depth+1))
        elif isinstance(item,list):stack.extend((child,depth+1) for child in item)
    return result

def load_object(value,**options):
    result=strict_loads(value,**options)
    if not isinstance(result,dict):raise ValueError("Expected JSON object")
    return result

def load_array(value,**options):
    result=strict_loads(value,**options)
    if not isinstance(result,list):raise ValueError("Expected JSON array")
    return result

def pointer_escape(token):
    return token.replace("~","~0").replace("/","~1")

def pointer_tokens(pointer):
    import re
    if pointer=="":return ()
    if not isinstance(pointer,str) or not pointer.startswith("/"):raise ValueError("Invalid JSON pointer")
    tokens=pointer[1:].split("/")
    if any(re.search(r"~(?![01])",t) for t in tokens):raise ValueError("Invalid pointer escape")
    return tuple(t.replace("~1","/").replace("~0","~") for t in tokens)

def pointer_get(document,pointer):
    for token in pointer_tokens(pointer):
        if isinstance(document,dict):document=document[token]
        elif isinstance(document,list):
            if not token.isascii() or not token.isdigit() or len(token)>12 or (len(token)>1 and token[0]=="0"):raise KeyError(token)
            index=int(token)
            if index>=len(document):raise KeyError(token)
            document=document[index]
        else:raise KeyError(token)
    return document

def pointer_exists(document,pointer):
    try:pointer_get(document,pointer)
    except KeyError:return False
    return True

def merge_patch(document,patch):
    if not isinstance(patch,dict):return json_clone(patch)
    result=json_clone(document) if isinstance(document,dict) else {}
    for key,value in patch.items():
        if value is None:result.pop(key,None)
        else:result[key]=merge_patch(result.get(key),value)
    return result

def strict_lines(text,*,max_records=1000,max_bytes=1048576,max_depth=64,max_nodes=None):
    if not isinstance(text,str) or type(max_records) is not int or max_records<1 or type(max_bytes) is not int or max_bytes<1 or len(text.encode("utf-8"))>max_bytes:
        raise ValueError("Invalid JSON lines budget")
    if type(max_depth) is not int or not 1<=max_depth<=128:raise ValueError("Invalid JSON budget")
    if max_nodes is not None and (type(max_nodes) is not int or max_nodes<1):raise ValueError("Invalid JSON node budget")
    result=[]
    start=0
    while start<len(text):
        end=text.find('\n',start)
        if end<0:end=len(text)
        line=text[start:end]
        start=end+1
        if not line.strip():continue
        if len(result)>=max_records:raise ValueError("Too many JSON records")
        result.append(strict_loads(line,max_bytes=max_bytes,max_depth=max_depth,max_nodes=max_nodes))
    return result

def encoded_json_size(value):
    return len(dumps(value).encode("utf-8"))


def pointer_join(*tokens):
    if any(not isinstance(token,str) for token in tokens):
        raise TypeError("Expected pointer tokens")
    return "".join("/"+pointer_escape(token) for token in tokens)

def pointer_parent(pointer):
    tokens=pointer_tokens(pointer)
    if not tokens: raise ValueError("Root pointer has no parent")
    return pointer_join(*tokens[:-1])

def pointer_depth(pointer):
    return len(pointer_tokens(pointer))

def _pointer_index(token,length,*,allow_end=False):
    if allow_end and token=="-": return length
    if not token.isascii() or not token.isdigit() or len(token)>12 or (len(token)>1 and token[0]=="0"):
        raise KeyError(token)
    index=int(token)
    if index>=length+int(allow_end): raise KeyError(token)
    return index

def _pointer_change(document,pointer,operation,value=None):
    tokens=pointer_tokens(pointer)
    if not tokens:
        if operation=="remove": raise ValueError("Cannot remove the root document")
        return json_clone(value)
    result=json_clone(document)
    parent=pointer_get(result,pointer_join(*tokens[:-1]))
    key=tokens[-1]
    if isinstance(parent,dict):
        if operation!="add" and key not in parent: raise KeyError(key)
        if operation=="remove": del parent[key]
        else: parent[key]=json_clone(value)
    elif isinstance(parent,list):
        index=_pointer_index(key,len(parent),allow_end=operation=="add")
        if operation=="add": parent.insert(index,json_clone(value))
        elif operation=="replace": parent[index]=json_clone(value)
        else: del parent[index]
    else: raise KeyError(key)
    return result

def pointer_add(document,pointer,value):
    """Return a new document with a member added or an array item inserted."""
    return _pointer_change(document,pointer,"add",value)

def pointer_replace(document,pointer,value):
    return _pointer_change(document,pointer,"replace",value)

def pointer_remove(document,pointer):
    return _pointer_change(document,pointer,"remove")

def pointer_copy(document,source,destination):
    return pointer_add(document,destination,pointer_get(document,source))

def pointer_move(document,source,destination):
    source_tokens=pointer_tokens(source)
    dest_tokens=pointer_tokens(destination)
    value=pointer_get(document,source)
    if source_tokens==dest_tokens: return json_clone(document)
    if dest_tokens[:len(source_tokens)]==source_tokens:
        raise ValueError("Cannot move a value into its descendant")
    return pointer_add(pointer_remove(document,source),destination,value)

def pointer_test(document,pointer,value):
    """Test strict JSON equality, distinguishing booleans from numbers."""
    return json_equal(pointer_get(document,pointer),value)

def apply_json_patch(document,operations,*,max_operations=100,max_bytes=1048576):
    """Apply a bounded patch atomically to a detached document.
    
    Root removal is unsupported. Failed tests raise ValueError.
    """
    if type(max_operations) is not int or not 1<=max_operations<=1000:
        raise ValueError("Invalid patch operation budget")
    if type(max_bytes) is not int or not 1<=max_bytes<=16*1048576:
        raise ValueError("Invalid patch byte budget")
    if not isinstance(operations,list) or len(operations)>max_operations:
        raise ValueError("Invalid patch operations")
    if encoded_json_size(document)>max_bytes or encoded_json_size(operations)>max_bytes:
        raise ValueError("Patch byte budget exceeded")
    result=json_clone(document)
    for operation in operations:
        if not isinstance(operation,dict) or "op" not in operation or "path" not in operation:
            raise ValueError("Invalid patch operation")
        name,path=operation["op"],operation["path"]
        if name=="add": result=pointer_add(result,path,operation["value"])
        elif name=="replace": result=pointer_replace(result,path,operation["value"])
        elif name=="remove": result=pointer_remove(result,path)
        elif name=="copy": result=pointer_copy(result,operation["from"],path)
        elif name=="move": result=pointer_move(result,operation["from"],path)
        elif name=="test":
            if not pointer_test(result,path,operation["value"]):
                raise ValueError("Patch test failed")
        else: raise ValueError("Unknown patch operation")
        if encoded_json_size(result)>max_bytes: raise ValueError("Patch byte budget exceeded")
    return result

def pointer_child(pointer,token):
    return pointer_join(*pointer_tokens(pointer),token)

def pointer_is_ancestor(ancestor,descendant,*,inclusive=False):
    left,right=pointer_tokens(ancestor),pointer_tokens(descendant)
    return right[:len(left)]==left and (inclusive or len(left)<len(right))

def pointer_get_or(document,pointer,default=None):
    try: return json_clone(pointer_get(document,pointer))
    except KeyError: return json_clone(default)

def pointer_children(document,pointer=''):
    value=pointer_get(document,pointer)
    if isinstance(value,dict): keys=value.keys()
    elif isinstance(value,list): keys=map(str,range(len(value)))
    else: return ()
    return tuple(pointer_child(pointer,key) for key in keys)

def pointer_type(document,pointer=''):
    value=pointer_get(document,pointer)
    if value is None: return 'null'
    if type(value) is bool: return 'boolean'
    if isinstance(value,(int,float)): return 'number'
    if isinstance(value,str): return 'string'
    if isinstance(value,list): return 'array'
    if isinstance(value,dict): return 'object'
    raise TypeError('Expected JSON value')

def pointer_select(document,pointers,*,maximum=100):
    if type(maximum) is not int or not 1<=maximum<=1000 or not isinstance(pointers,(tuple,list)) or len(pointers)>maximum: raise ValueError('Invalid pointer selection')
    if len(set(pointers))!=len(pointers): raise ValueError('Duplicate pointer')
    return {p:json_clone(pointer_get(document,p)) for p in pointers}

def pointer_missing(document,pointers):
    if not isinstance(pointers,(tuple,list)) or len(pointers)>1000: raise ValueError('Invalid pointer selection')
    return tuple(p for p in pointers if not pointer_exists(document,p))

def pointer_siblings(document,pointer):
    parent=pointer_parent(pointer)
    return tuple(p for p in pointer_children(document,parent) if p!=pointer)

def pointer_walk(document,*,maximum=1000):
    if type(maximum) is not int or not 1<=maximum<=100000: raise ValueError('Invalid node budget')
    stack=['']; seen=0
    while stack:
        pointer=stack.pop(); seen+=1
        if seen>maximum: raise ValueError('JSON node budget exceeded')
        yield pointer
        value=pointer_get(document,pointer)
        if isinstance(value,(dict,list)) and len(value)>maximum-seen-len(stack):
            raise ValueError('JSON node budget exceeded')
        stack.extend(reversed(pointer_children(document,pointer)))

def pointer_leaf_paths(document,*,maximum=1000):
    leaves=[]
    for pointer in pointer_walk(document,maximum=maximum):
        value=pointer_get(document,pointer)
        if not isinstance(value,(dict,list)) or not value:leaves.append(pointer)
    return tuple(leaves)

def pointer_require_type(document,pointer,expected):
    actual=pointer_type(document,pointer)
    if actual!=expected: raise ValueError("Unexpected JSON type")
    return json_clone(pointer_get(document,pointer))

def pointer_replace_many(document,replacements):
    if not isinstance(replacements,dict) or len(replacements)>1000: raise ValueError("Invalid replacements")
    return apply_json_patch(document,[{"op":"replace","path":p,"value":v} for p,v in replacements.items()],max_operations=1000)

def pointer_test_many(document,expected):
    if not isinstance(expected,dict) or len(expected)>1000: raise ValueError("Invalid expectations")
    return all(pointer_exists(document,p) and pointer_test(document,p,v) for p,v in expected.items())

def pointer_compare_exchange(document,pointer,expected,value):
    if not pointer_test(document,pointer,expected): raise ValueError("Comparison failed")
    return pointer_replace(document,pointer,value)

def pointer_increment(document,pointer,amount=1):
    current=pointer_get(document,pointer)
    if type(current) is not int or type(amount) is not int: raise TypeError("Expected integers")
    return pointer_replace(document,pointer,current+amount)

def pointer_toggle(document,pointer):
    current=pointer_get(document,pointer)
    if type(current) is not bool: raise TypeError("Expected boolean")
    return pointer_replace(document,pointer,not current)

def pointer_append(document,pointer,value):
    if not isinstance(pointer_get(document,pointer),list): raise TypeError("Expected array")
    return pointer_add(document,pointer_child(pointer,"-"),value)

def pointer_redact(document,pointers,replacement=None):
    if not isinstance(pointers,(list,tuple)) or len(pointers)>1000: raise ValueError("Invalid pointers")
    result=json_clone(document)
    for p in pointers:
        if pointer_exists(result,p): result=pointer_replace(result,p,replacement)
    return result

def pointer_type_report(document,*,maximum=1000):
    return {p:pointer_type(document,p) for p in pointer_walk(document,maximum=maximum)}

def pointer_assert_paths(document,pointers):
    missing=pointer_missing(document,pointers)
    if missing: raise ValueError("Required JSON paths missing")
    return pointer_select(document,pointers,maximum=1000)

def structural_diff(before, after, *, maximum=1000):
    """Return changed JSON paths without exposing their values."""
    if type(maximum) is not int or not 1 <= maximum <= 100000:
        raise ValueError("Invalid diff budget")
    stack = [("", before, after)]
    missing = object()
    changes = {}
    visited = 0
    while stack:
        path, left, right = stack.pop()
        visited += 1
        if visited > maximum:
            raise ValueError("JSON diff budget exceeded")
        if left is missing or right is missing:
            changes[path] = "added" if left is missing else "removed"
        elif type(left) is dict and type(right) is dict:
            keys = list(dict.fromkeys((*left, *right)))
            if len(keys) > maximum - visited - len(stack):
                raise ValueError("JSON diff budget exceeded")
            stack.extend((pointer_child(path,k), left.get(k,missing), right.get(k,missing)) for k in reversed(keys))
        elif type(left) is list and type(right) is list:
            count = max(len(left),len(right))
            if count > maximum - visited - len(stack):
                raise ValueError("JSON diff budget exceeded")
            stack.extend((pointer_child(path,str(i)), left[i] if i<len(left) else missing,
                          right[i] if i<len(right) else missing) for i in reversed(range(count)))
        elif not json_equal(left,right):
            changes[path] = "modified"
    return changes

def restricted_json_patch(document, operations, *, allowed_paths, max_operations=100, max_bytes=1048576):
    """Apply edits only to explicitly authorized pointer subtrees.

    Move operations require source and destination authorization.
    """
    if not isinstance(allowed_paths,(list,tuple)) or not 1<=len(allowed_paths)<=100:
        raise ValueError("Invalid patch allowlist")
    allowed=tuple(pointer_tokens(path) for path in allowed_paths)
    if type(max_operations) is not int or not 1<=max_operations<=1000 or not isinstance(operations,list) or len(operations)>max_operations:
        raise ValueError("Invalid patch operations")
    def permitted(path):
        tokens=pointer_tokens(path)
        return any(tokens[:len(prefix)]==prefix for prefix in allowed)
    for operation in operations:
        if not isinstance(operation,dict) or "path" not in operation:
            raise ValueError("Invalid patch operation")
    if type(max_bytes) is not int or not 1<=max_bytes<=16*1048576:
        raise ValueError("Invalid patch byte budget")
    if encoded_json_size(operations)>max_bytes:
        raise ValueError("Patch byte budget exceeded")
    # Check each operation against the evolving document. Array insertions
    # and removals shift sibling indices, so authorize their parent as well.
    result=apply_json_patch(document,[],max_operations=max_operations,max_bytes=max_bytes)
    def check(path, *, shifts=False):
        if not permitted(path):
            raise PermissionError("Patch path denied")
        tokens=pointer_tokens(path)
        if shifts and tokens:
            parent=pointer_join(*tokens[:-1])
            if isinstance(pointer_get(result,parent),list) and not permitted(parent):
                raise PermissionError("Patch array parent denied")
    for operation in operations:
        name=operation.get("op")
        check(operation["path"],shifts=name in ("add","remove","copy","move"))
        if name in ("copy","move"):
            check(operation.get("from"),shifts=name=="move")
        result=apply_json_patch(result,[operation],max_operations=max_operations,max_bytes=max_bytes)
    return result
