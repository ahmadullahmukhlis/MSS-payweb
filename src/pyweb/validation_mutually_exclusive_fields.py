from collections.abc import Mapping

def exclusive_fields(data, fields, *, required=False):
    if not isinstance(data,Mapping) or isinstance(fields,str):
        raise TypeError("Expected mapping and field collection")
    fields=tuple(fields)
    if not fields or any(not isinstance(f,str) or not f for f in fields) or len(set(fields))!=len(fields):
        raise ValueError("Invalid fields")
    count=sum(f in data and data[f] is not None for f in fields)
    return count==1 if required else count<=1


def field_group(fields):
    from itertools import islice
    if isinstance(fields,(str,bytes)): raise ValueError('Expected field collection')
    rows=tuple(islice(fields,101))
    if not 1<=len(rows)<=100 or any(not isinstance(k,str) or not k for k in rows) or len(set(rows))!=len(rows): raise ValueError('Invalid fields')
    return rows


def populated_fields(data,fields):
    if not isinstance(data,Mapping): raise TypeError('Expected mapping')
    return tuple(k for k in field_group(fields) if k in data and data[k] is not None)


def missing_group_fields(data,fields):
    rows=field_group(fields);found=set(populated_fields(data,rows))
    return tuple(k for k in rows if k not in found)


def field_group_cardinality(data,fields,*,minimum=0,maximum=None):
    rows=field_group(fields);maximum=len(rows) if maximum is None else maximum
    if type(minimum) is not int or type(maximum) is not int or not 0<=minimum<=maximum<=len(rows): raise ValueError('Invalid bounds')
    return minimum<=len(populated_fields(data,rows))<=maximum


def all_or_none_fields(data,fields):
    rows=field_group(fields)
    return len(populated_fields(data,rows)) in (0,len(rows))


def exactly_one_field(data,fields):
    return field_group_cardinality(data,fields,minimum=1,maximum=1)


def select_exclusive_field(data,fields,*,required=True):
    if type(required) is not bool: raise ValueError('Invalid required flag')
    rows=populated_fields(data,fields)
    if len(rows)>1 or required and not rows: raise ValueError('Exclusive field mismatch')
    return (rows[0],data[rows[0]]) if rows else None


def field_group_errors(data,groups):
    if not isinstance(groups,Mapping) or len(groups)>100: raise ValueError('Invalid group inventory')
    return {name:'exclusive' for name,fields in groups.items() if not exactly_one_field(data,fields)}


def required_group_selection(data,trigger,groups):
    if not isinstance(data,Mapping) or not isinstance(groups,Mapping) or len(groups)>100 or trigger not in data or data[trigger] not in groups: raise ValueError('Unknown group selector')
    return select_exclusive_field(data,groups[data[trigger]])


def exclusive_group_rule(fields,*,required=False):
    rows=field_group(fields)
    if type(required) is not bool: raise ValueError('Invalid flag')
    return lambda data:exclusive_fields(data,rows,required=required)

def group_population_count(data,fields):
    return len(populated_fields(data,fields))

def group_is_empty(data,fields):
    return not populated_fields(data,fields)

def group_is_full(data,fields):
    return not missing_group_fields(data,fields)

def group_population_report(data,fields):
    rows=field_group(fields);found=populated_fields(data,rows)
    return {'populated':found,'missing':missing_group_fields(data,rows),'count':len(found)}

def group_require_cardinality(data,fields,*,minimum=0,maximum=None):
    rows=field_group(fields)
    if not field_group_cardinality(data,rows,minimum=minimum,maximum=maximum): raise ValueError('Invalid field cardinality')
    return {k:data[k] for k in populated_fields(data,rows)}

def group_require_all_or_none(data,fields):
    rows=field_group(fields)
    if not all_or_none_fields(data,rows): raise ValueError('Partial group')
    return {k:data[k] for k in populated_fields(data,rows)}

def group_inventory(groups):
    if not isinstance(groups,Mapping) or len(groups)>100 or any(not isinstance(k,str) or not k for k in groups): raise ValueError('Invalid groups')
    return {k:field_group(v) for k,v in groups.items()}

def group_overlap(groups):
    owners={}
    for group,keys in group_inventory(groups).items():
        for key in keys: owners.setdefault(key,[]).append(group)
    return {k:tuple(v) for k,v in owners.items() if len(v)>1}

def group_require_disjoint(groups):
    rows=group_inventory(groups)
    if group_overlap(rows): raise ValueError('Overlapping groups')
    return rows

def group_batch_report(data,groups):
    rows=group_inventory(groups)
    return {k:group_population_report(data,v) for k,v in rows.items()}

def group_policy(fields,*,minimum=0,maximum=None):
    rows=field_group(fields);maximum=len(rows) if maximum is None else maximum
    if type(minimum) is not int or type(maximum) is not int or not 0<=minimum<=maximum<=len(rows): raise ValueError('Invalid group policy')
    return {'fields':rows,'minimum':minimum,'maximum':maximum}

def group_policy_inventory(policies):
    if not isinstance(policies,Mapping) or len(policies)>100 or any(not isinstance(k,str) or not k or not isinstance(v,dict) for k,v in policies.items()): raise ValueError('Invalid policies')
    return {k:group_policy(**v) for k,v in policies.items()}

def group_policy_violations(data,policies):
    rows=group_policy_inventory(policies)
    return {k:group_population_report(data,v['fields'])['count'] for k,v in rows.items() if not field_group_cardinality(data,**v)}

def group_policy_require(data,policies):
    rows=group_policy_inventory(policies)
    if group_policy_violations(data,rows): raise ValueError('Group contract failed')
    return {k:group_require_cardinality(data,**v) for k,v in rows.items()}

def group_policy_report(data,policies):
    rows=group_policy_inventory(policies);violations=group_policy_violations(data,rows)
    return {'valid':not violations,'violations':violations,'groups':{k:group_population_report(data,v['fields']) for k,v in rows.items()}}

def group_policy_disjoint(policies):
    rows=group_policy_inventory(policies);group_require_disjoint({k:v['fields'] for k,v in rows.items()})
    return rows

def group_policy_batch(records,policies,*,maximum=1000):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=10000: raise ValueError('Invalid batch budget')
    rows=tuple(islice(records,maximum+1));policies=group_policy_inventory(policies)
    if len(rows)>maximum: raise ValueError('Batch exceeds budget')
    return tuple(group_policy_report(v,policies) for v in rows)

def group_policy_require_batch(records,policies,**options):
    rows=group_policy_batch(records,policies,**options)
    if any(not v['valid'] for v in rows): raise ValueError('Invalid group batch')
    return rows

def group_policy_invalid_indices(records,policies,**options):
    return tuple(i for i,v in enumerate(group_policy_batch(records,policies,**options)) if not v['valid'])

def group_policy_dependency(policies):
    rows=group_policy_inventory(policies)
    return lambda data:group_policy_require(data,rows)
