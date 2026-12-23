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

def command_search_score(row,query):
    row=command_inventory([row])[0]
    if not isinstance(query,str) or not query.strip() or len(query)>200:raise ValueError("Invalid query")
    q=query.casefold().strip();name=row["name"].casefold();description=row["description"].casefold()
    if name==q:return 1000
    if name.startswith(q):return 500
    if q in name:return 250
    if all(w in name+" "+description for w in q.split()):return 100
    return 0

def ranked_command_search(rows,query,*,limit=20):
    if type(limit) is not int or not 1<=limit<=100:raise ValueError("Invalid limit")
    result=[(command_search_score(row,query),row) for row in command_inventory(rows)]
    return tuple(row for score,row in sorted(result,key=lambda x:(-x[0],x[1]["name"])) if score)[:limit]

def command_namespace_counts(rows):
    return {k:len(v) for k,v in group_commands(rows).items()}

def command_catalog_digest(rows):
    import hashlib,json
    data=sorted(command_inventory(rows),key=lambda r:r["name"])
    return hashlib.sha256(json.dumps(data,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()

def command_catalog_snapshot(rows):
    rows=command_inventory(rows)
    return {"commands":rows,"digest":command_catalog_digest(rows)}

def verify_command_catalog_snapshot(snapshot):
    import hmac
    if not isinstance(snapshot,dict) or set(snapshot)!={"commands","digest"} or not isinstance(snapshot["digest"],str):raise ValueError("Invalid snapshot")
    rows=command_inventory(snapshot["commands"])
    if not hmac.compare_digest(command_catalog_digest(rows),snapshot["digest"]):raise ValueError("Invalid digest")
    return rows

def require_commands(rows,names):
    rows=command_inventory(rows)
    if not isinstance(names,(tuple,list)) or not set(names)<={r["name"] for r in rows}:raise LookupError("Required command missing")
    return rows

def command_namespace_select(rows,namespaces):
    if not isinstance(namespaces,(list,tuple)) or any(not isinstance(n,str) for n in namespaces):raise ValueError("Invalid namespaces")
    groups=group_commands(rows)
    return tuple(r for n in namespaces for r in groups.get(n,[]))

def command_release_compatibility(previous,current):
    a,b=map(verify_command_catalog_snapshot,(previous,current))
    changes=command_catalog_changes(a,b)
    return {**changes,"compatible":not changes["removed"]}

def require_command_release(previous,current):
    report=command_release_compatibility(previous,current)
    if not report["compatible"]:raise ValueError("Command removed")
    return report

def command_namespace_tree(rows):
    result={}
    for row in command_inventory(rows):
        node=result
        for part in row["name"].split(":"): node=node.setdefault(part,{})
        node["__command__"]=row
    return result

def command_exact_or_suggest(rows,name):
    items=command_inventory(rows)
    for row in items:
        if row["name"]==name: return {"match":row,"suggestions":()}
    return {"match":None,"suggestions":tuple(suggestions(name,[r["name"] for r in items]))}

def command_descriptions_missing(rows):
    return tuple(r["name"] for r in command_inventory(rows) if not r["description"].strip())

def command_require_descriptions(rows):
    items=command_inventory(rows)
    if command_descriptions_missing(items): raise ValueError("Command description missing")
    return items

def command_catalog_merge(*catalogs):
    return command_inventory(row for rows in catalogs for row in command_inventory(rows))

def command_catalog_select(rows,names):
    items={r["name"]:r for r in command_inventory(rows)}
    if not isinstance(names,(tuple,list)) or len(names)>1000 or len(set(names))!=len(names) or not set(names)<=items.keys(): raise ValueError("Invalid command selection")
    return tuple(items[n] for n in names)

def command_catalog_exclude(rows,names):
    excluded=set(names)
    return tuple(r for r in command_inventory(rows) if r["name"] not in excluded)

def command_namespace_report(rows,namespace):
    items=require_command_namespace(rows,namespace)
    return {"namespace":namespace,"count":len(items),"commands":tuple(r["name"] for r in items)}

def command_description_changes(previous,current):
    a={r["name"]:r["description"] for r in command_inventory(previous)}; b={r["name"]:r["description"] for r in command_inventory(current)}
    return {k:{"before":a[k],"after":b[k]} for k in sorted(a.keys()&b.keys()) if a[k]!=b[k]}

def command_release_requirements(rows,*,required=(),namespaces=()):
    items=command_inventory(rows); names={r["name"] for r in items}; groups=set(command_namespaces(items))
    missing=tuple(k for k in dict.fromkeys(required) if k not in names); missing_groups=tuple(k for k in dict.fromkeys(namespaces) if k not in groups)
    return {"ready":not missing and not missing_groups,"missing_commands":missing,"missing_namespaces":missing_groups}