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
