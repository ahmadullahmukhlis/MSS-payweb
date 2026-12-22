from collections.abc import Mapping

def required_keys(values, keys, *, reject_blank=True):
    if not isinstance(values,Mapping) or isinstance(keys,(str,bytes)):
        raise TypeError("Expected mapping and key collection")
    from itertools import islice
    if type(reject_blank) is not bool:raise ValueError('Invalid blank policy')
    keys=tuple(islice(keys,1001))
    if len(keys)>1000:raise ValueError('Too many configuration keys')
    if any(not isinstance(k,str) or not k for k in keys):
        raise ValueError("Invalid configuration key")
    missing=tuple(dict.fromkeys(k for k in keys if k not in values or values[k] is None or (reject_blank and isinstance(values[k],str) and not values[k].strip())))
    if missing:
        raise ValueError("Missing configuration keys: "+", ".join(missing))
    return {k:values[k] for k in keys}


def validate_schema(schema):
    if not isinstance(schema,Mapping) or len(schema)>1000 or any(not isinstance(k,str) or not k or not callable(v) for k,v in schema.items()): raise ValueError('Invalid configuration schema')
    return dict(schema)


def typed_config(values,schema,*,reject_unknown=False):
    schema=validate_schema(schema)
    if type(reject_unknown) is not bool: raise ValueError('Invalid unknown policy')
    rows=required_keys(values,schema)
    if reject_unknown and not values.keys()<=schema.keys(): raise ValueError('Unknown configuration key')
    from .orm_tools import sync_call
    return {k:sync_call(cast,rows[k]) for k,cast in schema.items()}


def config_with_defaults(values,defaults,schema):
    if not isinstance(values,Mapping) or not isinstance(defaults,Mapping): raise TypeError('Expected configuration mappings')
    schema=validate_schema(schema)
    if not defaults.keys()<=schema.keys(): raise ValueError('Unknown default key')
    return typed_config({**defaults,**values},schema)


def config_missing(values,keys,*,reject_blank=True):
    from itertools import islice
    if not isinstance(values,Mapping) or isinstance(keys,(str,bytes)) or type(reject_blank) is not bool: raise ValueError('Invalid configuration policy')
    rows=tuple(islice(keys,1001))
    if len(rows)>1000 or any(not isinstance(k,str) or not k for k in rows): raise ValueError('Invalid keys')
    return tuple(dict.fromkeys(k for k in rows if k not in values or values[k] is None or reject_blank and isinstance(values[k],str) and not values[k].strip()))


def config_unknown(values,schema):
    schema=validate_schema(schema)
    if not isinstance(values,Mapping) or len(values)>10000 or any(not isinstance(k,str) for k in values): raise ValueError('Invalid configuration')
    return tuple(sorted(values.keys()-schema.keys()))


def config_check(values,schema):
    from .orm_tools import sync_call
    schema=validate_schema(schema);missing=set(config_missing(values,schema));errors={}
    for k,cast in schema.items():
        if k in missing: errors[k]='missing'
        else:
            try: sync_call(cast,values[k])
            except (ValueError,TypeError,OverflowError): errors[k]='invalid'
    return errors


def config_optional(values,schema):
    from .orm_tools import sync_call
    schema=validate_schema(schema)
    if not isinstance(values,Mapping): raise TypeError('Expected mapping')
    return {k:sync_call(cast,values[k]) for k,cast in schema.items() if k in values and values[k] is not None}


def config_namespace(values,prefix):
    if not isinstance(values,Mapping) or not isinstance(prefix,str) or not prefix or len(prefix)>100 or len(values)>10000 or any(not isinstance(k,str) for k in values): raise ValueError('Invalid namespace')
    return {k[len(prefix):]:v for k,v in values.items() if k.startswith(prefix) and len(k)>len(prefix)}


def typed_namespace(values,prefix,schema):
    return typed_config(config_namespace(values,prefix),schema)


def config_schema_report(values,schema):
    errors=config_check(values,schema)
    return {'valid':not errors,'errors':errors,'unknown':config_unknown(values,schema)}

def config_present(values,keys,*,reject_blank=True):
    from itertools import islice
    if isinstance(keys,(str,bytes)): raise ValueError('Invalid keys')
    rows=tuple(islice(keys,1001));missing=set(config_missing(values,rows,reject_blank=reject_blank))
    return tuple(dict.fromkeys(k for k in rows if k not in missing))

def config_has_required(values,keys,*,reject_blank=True):
    return not config_missing(values,keys,reject_blank=reject_blank)

def config_only(values,keys):
    from .validation_mapping_keys import key_schema
    if not isinstance(values,Mapping): raise ValueError('Expected mapping')
    selected,_=key_schema(keys)
    return {k:v for k,v in values.items() if k in selected}

def config_without(values,keys):
    from .validation_mapping_keys import key_schema
    if not isinstance(values,Mapping): raise ValueError('Expected mapping')
    selected,_=key_schema(keys)
    return {k:v for k,v in values.items() if k not in selected}

def config_defaults_missing(values,defaults):
    if not isinstance(values,Mapping) or not isinstance(defaults,Mapping): raise TypeError('Expected configuration mapping')
    return {**defaults,**values}

def config_require_known(values,schema):
    if config_unknown(values,schema): raise ValueError('Unknown configuration key')
    return dict(values)

def config_typed_subset(values,schema,keys):
    schema=validate_schema(schema)
    from .validation_mapping_keys import key_schema
    selected,_=key_schema(keys)
    if not selected<=schema.keys(): raise ValueError('Unknown schema key')
    return typed_config(values,{k:cast for k,cast in schema.items() if k in selected})

def config_validate_optional(values,schema):
    schema=validate_schema(schema)
    if not isinstance(values,Mapping): raise TypeError('Expected configuration mapping')
    return config_check(values,{k:cast for k,cast in schema.items() if k in values and values[k] is not None})

def config_merge_schema(required,optional):
    required,optional=validate_schema(required),validate_schema(optional)
    if required.keys() & optional.keys(): raise ValueError('Overlapping configuration keys')
    return {**required,**optional}

def config_typed_with_optional(values,required,optional,*,reject_unknown=True):
    combined=config_merge_schema(required,optional)
    if type(reject_unknown) is not bool: raise ValueError('Invalid unknown policy')
    if reject_unknown: config_require_known(values,combined)
    return {**typed_config(values,required),**config_optional(values,optional)}

def config_rule_inventory(rules):
    if not isinstance(rules,Mapping) or len(rules)>100 or any(not isinstance(k,str) or not k or not callable(v) for k,v in rules.items()):raise ValueError("Invalid configuration rules")
    return dict(rules)

def config_rule_report(values,rules):
    from .orm_tools import sync_call
    if not isinstance(values,Mapping):raise ValueError("Invalid configuration")
    return {k:sync_call(v,dict(values)) is True for k,v in config_rule_inventory(rules).items()}

def config_rule_require(values,rules):
    if not all(config_rule_report(values,rules).values()):raise ValueError("Configuration rule rejected")
    return dict(values)

def config_conditional_required(condition,keys):
    from .orm_tools import sync_call
    from itertools import islice
    if not callable(condition) or isinstance(keys,str):raise ValueError("Invalid conditional rule")
    keys=tuple(islice(keys,1001));config_missing({},keys)
    return lambda values:sync_call(condition,values) is False or not config_missing(values,keys)

def config_exclusive_rule(keys):
    from itertools import islice
    if isinstance(keys,str):raise ValueError("Expected keys")
    keys=tuple(islice(keys,1001));config_missing({},keys)
    return lambda values:len(config_present(values,keys))<=1

def config_at_least_one_rule(keys):
    from itertools import islice
    if isinstance(keys,str):raise ValueError("Expected keys")
    keys=tuple(islice(keys,1001));config_missing({},keys)
    return lambda values:bool(config_present(values,keys))

def config_typed_rules(values,required,optional,rules):
    result=config_typed_with_optional(values,required,optional)
    return config_rule_require(result,rules)

def config_rule_failures(values,rules):
    return tuple(k for k,v in config_rule_report(values,rules).items() if not v)

def config_rule_fleet(configurations,rules):
    if not isinstance(configurations,dict) or len(configurations)>100:raise ValueError("Invalid configuration fleet")
    return {k:config_rule_failures(v,rules) for k,v in configurations.items()}

def config_rule_gate(load,rules):
    from .orm_tools import sync_call
    rules=config_rule_inventory(rules)
    return lambda:not config_rule_failures(sync_call(load),rules)
