from collections.abc import Mapping

def required_when(data, field, trigger, expected):
    if not isinstance(data,Mapping): raise TypeError("Expected mapping")
    if trigger not in data or data[trigger]!=expected: return True
    return field in data and data[field] is not None and (not isinstance(data[field],str) or bool(data[field].strip()))

def prohibited_when(data, field, trigger, expected):
    if not isinstance(data,Mapping): raise TypeError("Expected mapping")
    return trigger not in data or data[trigger]!=expected or field not in data

def present(data,field):
    if not isinstance(data,Mapping): raise TypeError('Expected mapping')
    return field in data and data[field] is not None and (not isinstance(data[field],str) or bool(data[field].strip()))

def required_unless(data,field,trigger,expected):
    if not isinstance(data,Mapping): raise TypeError('Expected mapping')
    return trigger in data and data[trigger]==expected or present(data,field)

def required_with(data,field,*others):
    if not isinstance(data,Mapping) or not others: raise ValueError('Invalid dependency')
    return not any(present(data,k) for k in others) or present(data,field)

def required_with_all(data,field,*others):
    if not isinstance(data,Mapping) or not others: raise ValueError('Invalid dependency')
    return not all(present(data,k) for k in others) or present(data,field)

def required_without(data,field,*others):
    if not isinstance(data,Mapping) or not others: raise ValueError('Invalid dependency')
    return all(present(data,k) for k in others) or present(data,field)

def required_without_all(data,field,*others):
    if not isinstance(data,Mapping) or not others: raise ValueError('Invalid dependency')
    return any(present(data,k) for k in others) or present(data,field)

def prohibited_unless(data,field,trigger,expected):
    if not isinstance(data,Mapping): raise TypeError('Expected mapping')
    return field not in data or trigger in data and data[trigger]==expected

def same_field(data,field,other):
    if not isinstance(data,Mapping): raise TypeError('Expected mapping')
    return field in data and other in data and type(data[field]) is type(data[other]) and data[field]==data[other]

def different_field(data,field,other):
    if not isinstance(data,Mapping): raise TypeError('Expected mapping')
    return field in data and other in data and not same_field(data,field,other)

def confirmed_field(data,field,*,suffix='_confirmation'):
    if not isinstance(field,str) or not isinstance(suffix,str) or not suffix: raise ValueError('Invalid field')
    return same_field(data,field,field+suffix)


def conditions_match(data,conditions,*,mode='all'):
    if not isinstance(data,Mapping) or not isinstance(conditions,Mapping) or not 1<=len(conditions)<=100 or mode not in ('all','any'): raise ValueError('Invalid conditions')
    checks=[k in data and type(data[k]) is type(v) and data[k]==v for k,v in conditions.items()]
    return all(checks) if mode=='all' else any(checks)


def require_if_conditions(data,field,conditions,*,mode='all'):
    return not conditions_match(data,conditions,mode=mode) or present(data,field)


def prohibit_if_conditions(data,field,conditions,*,mode='all'):
    return not conditions_match(data,conditions,mode=mode) or field not in data


def required_by_value(data,trigger,requirements):
    if not isinstance(data,Mapping) or not isinstance(requirements,Mapping) or trigger not in data or data[trigger] not in requirements: raise ValueError('Unknown trigger')
    fields=requirements[data[trigger]]
    if not isinstance(fields,(list,tuple)) or len(fields)>100: raise ValueError('Invalid fields')
    return tuple(k for k in fields if not present(data,k))


def exclude_when(data,fields,conditions):
    if not isinstance(fields,(list,tuple)) or len(fields)>100: raise ValueError('Invalid fields')
    return {k:v for k,v in data.items() if not (k in fields and conditions_match(data,conditions))}


def dependent_field_errors(data,dependencies):
    if not isinstance(dependencies,Mapping) or len(dependencies)>100: raise ValueError('Invalid dependencies')
    return {k:'required' for k,conditions in dependencies.items() if not require_if_conditions(data,k,conditions)}


def conditional_rule(conditions,rule,*,otherwise=True):
    from .orm_tools import sync_call
    if not callable(rule) or type(otherwise) is not bool or not isinstance(conditions,Mapping): raise ValueError('Invalid rule')
    conditions=dict(conditions)
    return lambda data:sync_call(rule,data) is True if conditions_match(data,conditions) else otherwise


def field_relation(data,left,right,compare):
    from .orm_tools import sync_call
    if not isinstance(data,Mapping) or not callable(compare): raise ValueError('Invalid comparison')
    return left in data and right in data and sync_call(compare,data[left],data[right]) is True


def dependent_fields_report(data,*,required,prohibited):
    if not isinstance(prohibited,Mapping) or len(prohibited)>100: raise ValueError('Invalid prohibitions')
    return {'missing':dependent_field_errors(data,required),'prohibited':tuple(k for k,c in prohibited.items() if not prohibit_if_conditions(data,k,c))}


def validate_dependent_fields(data,**rules):
    result=dependent_fields_report(data,**rules)
    if any(result.values()): raise ValueError('Dependent field validation failed')
    return dict(data)

def dependent_rule_document(*,field,conditions,action,mode='all'):
    if not isinstance(field,str) or not field or not isinstance(conditions,Mapping) or not 1<=len(conditions)<=100 or any(not isinstance(k,str) or not k for k in conditions) or action not in ('required','prohibited') or mode not in ('all','any'): raise ValueError('Invalid rule')
    from copy import deepcopy
    return {'field':field,'conditions':deepcopy(dict(conditions)),'action':action,'mode':mode}

def dependent_rule_inventory(rules):
    from itertools import islice
    rows=tuple(islice(rules,101))
    if len(rows)>100 or any(not isinstance(v,dict) for v in rows): raise ValueError('Invalid rule inventory')
    return tuple(dependent_rule_document(**v) for v in rows)

def dependent_rule_active(data,rule):
    row=dependent_rule_document(**rule)
    return conditions_match(data,row['conditions'],mode=row['mode'])

def dependent_rule_evaluate(data,rule):
    row=dependent_rule_document(**rule)
    fn=require_if_conditions if row['action']=='required' else prohibit_if_conditions
    return fn(data,row['field'],row['conditions'],mode=row['mode'])

def dependent_rule_violations(data,rules):
    rows=dependent_rule_inventory(rules)
    return tuple({'index':i,'field':row['field'],'action':row['action']} for i,row in enumerate(rows) if not dependent_rule_evaluate(data,row))

def dependent_rule_require(data,rules):
    if dependent_rule_violations(data,rules): raise ValueError('Conditional validation failed')
    return dict(data)

def dependent_rule_report(data,rules):
    rows=dependent_rule_inventory(rules);violations=dependent_rule_violations(data,rows)
    return {'valid':not violations,'active':tuple(i for i,v in enumerate(rows) if dependent_rule_active(data,v)),'violations':violations}

def dependent_rule_batch(records,rules,*,maximum=1000):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=10000: raise ValueError('Invalid budget')
    rows=tuple(islice(records,maximum+1));rules=dependent_rule_inventory(rules)
    if len(rows)>maximum: raise ValueError('Batch budget exceeded')
    return tuple(dependent_rule_report(v,rules) for v in rows)

def dependent_rule_require_batch(records,rules,**options):
    rows=dependent_rule_batch(records,rules,**options)
    if any(not v['valid'] for v in rows): raise ValueError('Conditional batch rejected')
    return rows

def dependent_rule_validator(rules):
    rows=dependent_rule_inventory(rules)
    return lambda data:not dependent_rule_violations(data,rows)
