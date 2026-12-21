"""Search registered CLI commands without executing them."""
from difflib import get_close_matches
from .cli_tables import show_records

def find_commands(rows, *, query=None, namespace=None):
    words=(query or "").casefold().split()
    namespace=namespace.casefold() if namespace else None
    return [row for row in rows if (not namespace or row["name"].casefold().startswith(namespace+":")) and all(word in (row["name"]+" "+row["description"]).casefold() for word in words)]

def suggestions(name, names):
    if not isinstance(name,str) or len(name)>200:
        return []
    return get_close_matches(name,sorted(set(names)),n=3,cutoff=0.55)

def unknown_command(name,names):
    from .cli_tables import clean_cell
    message="Unknown command: "+clean_cell(name)
    matches=suggestions(name,names)
    if matches:
        message+=". Did you mean: "+", ".join(matches)+"?"
    return message

def show_matches(rows, *, color_mode=None, stream=None):
    show_records("Matching commands",("Command","Description"),[{"Command":row["name"],"Description":row["description"]} for row in rows],color_mode=color_mode,stream=stream)


def command_inventory(rows,*,maximum=1000):
    from itertools import islice
    import re
    if type(maximum) is not int or not 1<=maximum<=10000: raise ValueError('Invalid command budget')
    rows=tuple(islice(rows,maximum+1));seen=set();result=[]
    if len(rows)>maximum: raise ValueError('Command budget exceeded')
    for row in rows:
        if not isinstance(row,dict) or not isinstance(row.get('name'),str) or not re.fullmatch(r'[a-z][a-z0-9:-]{0,199}',row['name']) or row['name'] in seen or not isinstance(row.get('description'),str) or len(row['description'])>4096: raise ValueError('Invalid command metadata')
        seen.add(row['name']);result.append(dict(row))
    return tuple(result)


def command_namespaces(rows):
    return tuple(sorted({r['name'].split(':',1)[0] for r in command_inventory(rows) if ':' in r['name']}))


def group_commands(rows):
    result={}
    for row in command_inventory(rows):
        group=row['name'].split(':',1)[0] if ':' in row['name'] else 'general'
        result.setdefault(group,[]).append(row)
    return result


def exact_command(rows,name):
    for row in command_inventory(rows):
        if row['name']==name: return row
    raise LookupError('Unknown command')


def command_prefix(rows,prefix,*,limit=20):
    if not isinstance(prefix,str) or len(prefix)>200 or type(limit) is not int or not 1<=limit<=100: raise ValueError('Invalid prefix search')
    return tuple(sorted((r['name'] for r in command_inventory(rows) if r['name'].startswith(prefix)))[:limit])


def search_commands(rows,query,*,namespace=None,limit=20):
    if not isinstance(query,str) or len(query)>200 or namespace is not None and (not isinstance(namespace,str) or len(namespace)>100) or type(limit) is not int or not 1<=limit<=100: raise ValueError('Invalid command search')
    return tuple(find_commands(command_inventory(rows),query=query,namespace=namespace)[:limit])


def command_search_report(rows,query,*,namespace=None,limit=20):
    rows=command_inventory(rows);matches=search_commands(rows,query,namespace=namespace,limit=limit)
    return {'query':query,'count':len(matches),'matches':matches,'suggestions':() if matches else tuple(suggestions(query,[r['name'] for r in rows]))}


def command_catalog_changes(previous,current):
    a={r['name']:r for r in command_inventory(previous)};b={r['name']:r for r in command_inventory(current)}
    return {'added':tuple(sorted(b.keys()-a.keys())),'removed':tuple(sorted(a.keys()-b.keys())),'changed':tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}


def command_catalog_json(rows):
    import json
    return json.dumps(command_inventory(rows),ensure_ascii=False,allow_nan=False,separators=(',',':'))


def require_command_namespace(rows,namespace):
    if namespace not in command_namespaces(rows): raise LookupError('Unknown command namespace')
    return tuple(find_commands(command_inventory(rows),namespace=namespace))
