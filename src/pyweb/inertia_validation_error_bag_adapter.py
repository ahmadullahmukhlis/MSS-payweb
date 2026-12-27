from .inertia import key
def error_bag(errors,*,name=None,max_fields=100):
    if not isinstance(errors,dict) or type(max_fields) is not int or not 1<=max_fields<=1000 or len(errors)>max_fields:raise ValueError("Invalid errors")
    result={}
    for field,message in errors.items():
        if not isinstance(field,str) or not field or len(field)>200 or any(part in ("__proto__","constructor","prototype") for part in field.split(".")):raise ValueError("Invalid field")
        if not isinstance(message,str) or len(message)>1000:raise ValueError("Invalid message")
        result[field]=message
    if name is None:return result
    if not key(name):raise ValueError("Invalid bag")
    return {name:result}

def validate_bags(bags,*,max_total=100):
    if type(max_total) is not int or not 1<=max_total<=1000 or not isinstance(bags,dict) or len(bags)>32:raise ValueError("Invalid bags")
    result={};total=0
    for name,fields in bags.items():
        if not isinstance(name,str) or not key(name):raise ValueError('Invalid bag')
        result.update(error_bag(fields,name=name,max_fields=max_total))
        total+=len(fields)
        if total>max_total:raise ValueError("Error bag budget exceeded")
    return result

def merge_bags(*bags, max_total=100):
    merged={}
    for group in bags:
        for name,fields in validate_bags(group,max_total=max_total).items():
            current=merged.setdefault(name,{})
            if current.keys()&fields.keys():raise ValueError("Duplicate error field")
            current.update(fields)
    return validate_bags(merged,max_total=max_total)

def select_bag(bags,name):
    if not key(name):raise ValueError("Invalid bag")
    return validate_bags(bags).get(name,{})

def select_fields(errors,fields):
    errors=error_bag(errors)
    if not isinstance(fields,(tuple,list)) or len(fields)>100 or any(not isinstance(n,str) for n in fields):raise ValueError("Invalid fields")
    return {name:errors[name] for name in dict.fromkeys(fields) if name in errors}

def field_names(errors):
    return tuple(sorted(error_bag(errors)))

def error_count(bags):
    return sum(len(fields) for fields in validate_bags(bags).values())

def nonempty_bags(bags):
    return tuple(name for name,fields in validate_bags(bags).items() if fields)

def without_fields(errors,fields):
    errors=error_bag(errors)
    if not isinstance(fields,(tuple,list)) or any(not isinstance(n,str) for n in fields):raise ValueError("Invalid fields")
    return {name:value for name,value in errors.items() if name not in fields}

def bag_report(bags):
    bags=validate_bags(bags)
    return {"counts":{name:len(fields) for name,fields in bags.items()},"total":error_count(bags),"nonempty":nonempty_bags(bags)}

def bag_json(bags,*,max_bytes=65536):
    import json
    if type(max_bytes) is not int or not 1<=max_bytes<=1048576:raise ValueError("Invalid byte budget")
    raw=json.dumps(validate_bags(bags),ensure_ascii=False,separators=(",",":"))
    if len(raw.encode("utf-8"))>max_bytes:raise ValueError("Error bags exceed budget")
    return raw


def validation_messages(errors):
    if not isinstance(errors,dict) or len(errors)>1000: raise ValueError('Invalid error mapping')
    result={}
    for name,messages in errors.items():
        if not isinstance(messages,(tuple,list)) or not 1<=len(messages)<=100 or any(not isinstance(v,str) or len(v)>1000 for v in messages): raise ValueError('Invalid messages')
        result[name]=messages[0]
    return error_bag(result,max_fields=1000)


def validation_bag(errors,*,name='default'):
    return error_bag(validation_messages(errors),name=name,max_fields=1000)


def exception_bag(exc,*,name='default'):
    from .validation import ValidationError
    if not isinstance(exc,ValidationError): raise TypeError('Expected validation error')
    return validation_bag(exc.errors,name=name)


def prefix_fields(errors,prefix):
    if not isinstance(prefix,str) or not prefix: raise ValueError('Invalid prefix')
    return error_bag({prefix+'.'+k:v for k,v in error_bag(errors).items()})


def rename_fields(errors,aliases):
    if not isinstance(aliases,dict) or len(aliases)>100: raise ValueError('Invalid aliases')
    result={}
    for k,v in error_bag(errors).items():
        name=aliases.get(k,k)
        if not isinstance(name,str) or name in result: raise ValueError('Invalid field alias')
        result[name]=v
    return error_bag(result)


def replace_bag(bags,name,errors):
    if not isinstance(name,str) or not key(name):raise ValueError('Invalid bag')
    return validate_bags({**validate_bags(bags),**error_bag(errors,name=name)})


def remove_bag(bags,name):
    if not key(name): raise ValueError('Invalid bag')
    return {k:v for k,v in validate_bags(bags).items() if k!=name}


def translate_bag(errors,translator):
    from .orm_tools import sync_call
    if not callable(translator): raise TypeError('Expected translator')
    return error_bag({k:sync_call(translator,v) for k,v in error_bag(errors).items()})


def error_props(bags,*,selected=None):
    rows=validate_bags(bags)
    if selected is not None:
        if not key(selected): raise ValueError('Invalid selected bag')
        return {'errors':rows.get(selected,{})}
    return {'errors':rows}


def bag_changes(before,after):
    a=validate_bags(before);b=validate_bags(after)
    return {'added':tuple(sorted(b.keys()-a.keys())),'removed':tuple(sorted(a.keys()-b.keys())),'changed':tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}

def error_path_segments(field):
    error_bag({field:''});parts=tuple(field.split('.'))
    if len(parts)>32 or any(not v for v in parts):raise ValueError('Invalid error path')
    return parts

def error_tree(errors):
    rows=error_bag(errors);root={}
    for field,message in rows.items():
        parts=error_path_segments(field);node=root
        for part in parts[:-1]:
            if part in node and not isinstance(node[part],dict):raise ValueError('Conflicting error paths')
            node=node.setdefault(part,{})
        if parts[-1] in node:raise ValueError('Conflicting error paths')
        node[parts[-1]]=message
    return root

def flatten_error_tree(tree):
    result={}
    def visit(node,prefix=()):
        if not isinstance(node,dict) or len(prefix)>32:raise ValueError('Invalid error tree')
        for k,v in node.items():
            if not isinstance(k,str) or not k or '.' in k:raise ValueError('Invalid tree segment')
            if isinstance(v,dict):visit(v,(*prefix,k))
            else:
                result['.'.join((*prefix,k))]=v
                if len(result)>100:raise ValueError('Error budget exceeded')
    visit(tree)
    return error_bag(result)

def errors_under(errors,prefix,*,strip=True):
    parts=error_path_segments(prefix)
    if type(strip) is not bool:raise ValueError('Invalid strip policy')
    result={}
    for k,v in error_bag(errors).items():
        path=error_path_segments(k)
        if path[:len(parts)]==parts and len(path)>len(parts):result['.'.join(path[len(parts):]) if strip else k]=v
    return result

def error_group_prefixes(errors):
    result={}
    for k,v in error_bag(errors).items():result.setdefault(error_path_segments(k)[0],{})[k]=v
    return result

def error_clear_subtree(errors,prefix):
    parts=error_path_segments(prefix)
    return {k:v for k,v in error_bag(errors).items() if error_path_segments(k)[:len(parts)]!=parts}

def error_replace_subtree(errors,prefix,replacement):
    rows=error_clear_subtree(errors,prefix);updates=prefix_fields(replacement,prefix)
    return error_bag({**rows,**updates})

def error_field_changes(before,after):
    a,b=map(error_bag,(before,after))
    return {'added':tuple(sorted(b.keys()-a.keys())),'removed':tuple(sorted(a.keys()-b.keys())),'changed':tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}

def error_tree_bags(bags):
    return {k:error_tree(v) for k,v in validate_bags(bags).items()}

def error_bag_subtree_props(bags,name,prefix):
    return {'errors':errors_under(select_bag(bags,name),prefix)}
