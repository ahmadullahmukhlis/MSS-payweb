"""Application JSON configuration, with an explicit on-disk snapshot."""
import copy
import json
import os
import re
import tempfile
from pathlib import Path


def _reject_constant(value):
    raise ValueError('Non-finite JSON values are not supported')


def _read(path):
    with path.open(encoding='utf-8') as stream:
        value = json.load(stream, parse_constant=_reject_constant)
    if not isinstance(value, dict):
        raise ValueError(f'Configuration must be an object: {path.name}')
    return value


class Config:
    def __init__(self, values):
        self._values = copy.deepcopy(values)

    @staticmethod
    def cache_path(root='.'):
        return Path(root) / 'bootstrap/cache/config.json'

    @classmethod
    def load(cls, root='.', *, cached=True):
        root = Path(root)
        cache = cls.cache_path(root)
        if cached and cache.exists():
            if cache.is_symlink():
                raise ValueError('Configuration cache must not be a symlink')
            return cls(_read(cache))
        values = {}
        for path in sorted((root / 'config').glob('*.json')):
            if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]*', path.stem):
                raise ValueError(f'Invalid configuration namespace: {path.name}')
            values[path.stem] = _read(path)
        return cls(values)

    def get(self, key, default=None):
        value = self._values
        for part in key.split('.'):
            if not isinstance(value, dict) or part not in value:
                return copy.deepcopy(default)
            value = value[part]
        return copy.deepcopy(value)

    def has(self,key):
        value=self._values
        for part in key.split('.'):
            if not isinstance(value,dict) or part not in value: return False
            value=value[part]
        return True

    def require(self,key):
        if not self.has(key): raise KeyError(key)
        return self.get(key)

    def get_many(self,keys):
        if isinstance(keys,str): raise TypeError('Expected keys')
        return {key:self.get(key) for key in keys}

    def has_all(self,keys):
        if isinstance(keys,str): raise TypeError('Expected keys')
        return all(self.has(key) for key in keys)

    def has_any(self,keys):
        if isinstance(keys,str): raise TypeError('Expected keys')
        return any(self.has(key) for key in keys)

    def namespaces(self):
        return tuple(self._values)

    def integer(self,key):
        value=self.require(key)
        if type(value) is not int: raise TypeError('Expected integer configuration')
        return value

    def boolean(self,key):
        value=self.require(key)
        if type(value) is not bool: raise TypeError('Expected boolean configuration')
        return value

    def string(self,key):
        value=self.require(key)
        if not isinstance(value,str): raise TypeError('Expected string configuration')
        return value

    def array(self,key):
        value=self.require(key)
        if not isinstance(value,list): raise TypeError('Expected array configuration')
        return value

    @classmethod
    def build(cls, root='.'):
        values = cls.load(root, cached=False)._values
        path = cls.cache_path(root)
        path.parent.mkdir(parents=True, exist_ok=True)
        # Create the snapshot with owner-only permissions and replace atomically.
        fd, temporary = tempfile.mkstemp(prefix='.config-', dir=path.parent)
        try:
            with os.fdopen(fd, 'w', encoding='utf-8') as stream:
                json.dump(values, stream, ensure_ascii=False, allow_nan=False, sort_keys=True)
                stream.write('\n')
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, path)
        finally:
            Path(temporary).unlink(missing_ok=True)
        return path

    @classmethod
    def clear(cls, root='.'):
        cls.cache_path(root).unlink(missing_ok=True)

    def all(self):
        return copy.deepcopy(self._values)

    def mapping(self,key):
        value=self.require(key)
        if not isinstance(value,dict): raise TypeError('Expected mapping')
        return value

    def floating(self,key):
        import math
        value=self.require(key)
        if type(value) not in (int,float) or not math.isfinite(value): raise TypeError('Expected finite number')
        return float(value)

    def keys(self,namespace):
        return tuple(self.mapping(namespace))

    def with_value(self,key,value):
        if not isinstance(key,str) or not key or any(not part for part in key.split('.')): raise ValueError('Invalid key')
        values=self.all(); node=values; parts=key.split('.')
        for part in parts[:-1]:
            node=node.setdefault(part,{})
            if not isinstance(node,dict): raise ValueError('Scalar configuration parent')
        node[parts[-1]]=copy.deepcopy(value)
        return Config(values)

    def without(self,key):
        if not isinstance(key,str) or not key or any(not p for p in key.split('.')): raise ValueError('Invalid key')
        values=self.all();node=values;parts=key.split('.')
        for part in parts[:-1]:
            if not isinstance(node,dict) or part not in node: return Config(values)
            node=node[part]
        if isinstance(node,dict): node.pop(parts[-1],None)
        return Config(values)

    def overlay(self,values):
        if not isinstance(values,dict): raise TypeError('Expected mapping')
        def merge(a,b):
            return {**a,**{k:merge(a[k],v) if isinstance(v,dict) and isinstance(a.get(k),dict) else copy.deepcopy(v) for k,v in b.items()}}
        return Config(merge(self.all(),values))

    def only(self,*keys):
        result=Config({})
        for key in keys: result=result.with_value(key,self.require(key))
        return result

    def missing(self,keys):
        if not isinstance(keys,(tuple,list)) or len(keys)>500: raise ValueError('Invalid key selection')
        return tuple(k for k in keys if not self.has(k))

    def with_defaults(self,values):
        if not isinstance(values,dict): raise TypeError('Expected mapping')
        return Config(values).overlay(self.all())


    def require_many(self,keys):
        if not isinstance(keys,(list,tuple)) or len(keys)>500 or any(not isinstance(k,str) or not k or any(not p for p in k.split(".")) for k in keys) or len(set(keys))!=len(keys):
            raise ValueError("Invalid key selection")
        return {k:self.require(k) for k in keys}

    def present(self,keys):
        if not isinstance(keys,(list,tuple)) or len(keys)>500 or any(not isinstance(k,str) or not k for k in keys):
            raise ValueError("Invalid key selection")
        return tuple(dict.fromkeys(k for k in keys if self.has(k)))

    def namespace(self,name):
        return Config(self.mapping(name))

    def with_values(self,values):
        if not isinstance(values,dict) or len(values)>500:
            raise ValueError("Invalid configuration changes")
        result=self
        for k,v in values.items():
            result=result.with_value(k,v)
        return result

    def without_many(self,keys):
        if not isinstance(keys,(list,tuple)) or len(keys)>500:
            raise ValueError("Invalid key selection")
        result=self
        for key in keys:
            result=result.without(key)
        return result

    def with_default(self,key,value):
        return self if self.has(key) else self.with_value(key,value)

    def nonblank_string(self,key):
        value=self.string(key)
        if not value.strip():
            raise ValueError("Expected nonblank configuration")
        return value

    def bounded_integer(self,key,minimum,maximum):
        if type(minimum) is not int or type(maximum) is not int or minimum>maximum:
            raise ValueError("Invalid bounds")
        value=self.integer(key)
        if not minimum<=value<=maximum:
            raise ValueError("Configuration outside bounds")
        return value

    def string_array(self,key,*,maximum=1000):
        if type(maximum) is not int or not 0<=maximum<=10000:
            raise ValueError("Invalid array budget")
        value=self.array(key)
        if len(value)>maximum or any(not isinstance(v,str) for v in value):
            raise ValueError("Expected bounded string array")
        return tuple(value)

    def map_value(self,key,callback):
        from .orm_tools import sync_call
        if not callable(callback):
            raise TypeError("Expected callback")
        return self.with_value(key,sync_call(callback,self.require(key)))


def config_contract(rules):
    if not isinstance(rules,dict) or not 1<=len(rules)<=500:
        raise ValueError("Invalid configuration contract")
    for key,rule in rules.items():
        if not isinstance(key,str) or not re.fullmatch(r"[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)*",key) or not callable(rule):
            raise ValueError("Invalid configuration rule")
    return dict(rules)

def config_validate(config,rules):
    from .orm_tools import sync_call
    errors={}
    for key,rule in config_contract(rules).items():
        if not config.has(key):errors[key]="missing"
        elif sync_call(rule,config.get(key)) is not True:errors[key]="invalid"
    return errors

def config_require_contract(config,rules):
    if config_validate(config,rules):raise ValueError("Configuration contract failed")
    return config

def config_type_rule(kind):
    if kind not in (str,int,bool,float,list,dict):raise ValueError("Unsupported type")
    return lambda value:type(value) is kind

def config_range_rule(minimum,maximum):
    if type(minimum) is not int or type(maximum) is not int or minimum>maximum:raise ValueError("Invalid bounds")
    return lambda value:type(value) is int and minimum<=value<=maximum

def config_choice_rule(values):
    if not isinstance(values,(tuple,list)) or not 1<=len(values)<=100:raise ValueError("Invalid choices")
    values=copy.deepcopy(tuple(values))
    return lambda value:any(type(value) is type(v) and value==v for v in values)

def config_validated_overlay(config,values,rules):
    return config_require_contract(config.overlay(values),rules)

def config_environment_overlay(config,environment,bindings,rules):
    if not isinstance(bindings,dict) or len(bindings)>500:raise ValueError("Invalid bindings")
    from .orm_tools import sync_call
    result=config
    for key,binding in bindings.items():
        if not isinstance(binding,(tuple,list)) or len(binding)!=2 or not isinstance(binding[0],str) or not callable(binding[1]):raise ValueError("Invalid binding")
        name,parse=binding
        if name in environment:result=result.with_value(key,sync_call(parse,environment[name]))
    return config_require_contract(result,rules)

def config_contract_report(config,rules):
    errors=config_validate(config,rules)
    return {"valid":not errors,"checked":len(rules),"errors":errors}

def config_checked_load(root,rules,*,cached=True):
    return config_require_contract(Config.load(root,cached=cached),rules)


def config_nullable_rule(rule):
    if not callable(rule):
        raise TypeError("Expected rule")
    from .orm_tools import sync_call
    return lambda value: value is None or sync_call(rule, value) is True


def config_all_rules(*rules):
    if not 1 <= len(rules) <= 32 or any(not callable(rule) for rule in rules):
        raise ValueError("Invalid rule composition")
    from .orm_tools import sync_call
    return lambda value: all(sync_call(rule, value) is True for rule in rules)


def config_any_rule(*rules):
    if not 1 <= len(rules) <= 32 or any(not callable(rule) for rule in rules):
        raise ValueError("Invalid rule composition")
    from .orm_tools import sync_call
    return lambda value: any(sync_call(rule, value) is True for rule in rules)


def config_not_rule(rule):
    if not callable(rule):
        raise TypeError("Expected rule")
    from .orm_tools import sync_call
    return lambda value: sync_call(rule, value) is False


def config_text_length_rule(minimum, maximum):
    if type(minimum) is not int or type(maximum) is not int or not 0 <= minimum <= maximum <= 1048576:
        raise ValueError("Invalid text bounds")
    return lambda value: isinstance(value, str) and minimum <= len(value) <= maximum


def config_text_bytes_rule(maximum):
    if type(maximum) is not int or not 0 <= maximum <= 1048576:
        raise ValueError("Invalid byte budget")
    return lambda value: isinstance(value, str) and len(value.encode("utf-8")) <= maximum


def config_array_rule(item_rule, *, minimum=0, maximum=1000):
    if not callable(item_rule) or type(minimum) is not int or type(maximum) is not int or not 0 <= minimum <= maximum <= 10000:
        raise ValueError("Invalid array contract")
    from .orm_tools import sync_call
    return lambda value: isinstance(value, list) and minimum <= len(value) <= maximum and all(sync_call(item_rule, item) is True for item in value)


def config_object_rule(rules, *, allow_extra=False):
    if not isinstance(rules, dict) or len(rules) > 500 or any(not isinstance(k, str) or not k or not callable(v) for k, v in rules.items()) or type(allow_extra) is not bool:
        raise ValueError("Invalid object contract")
    checked = dict(rules)
    from .orm_tools import sync_call
    def validate(value):
        return isinstance(value, dict) and set(checked) <= set(value) and (allow_extra or set(checked) == set(value)) and all(sync_call(rule, value[key]) is True for key, rule in checked.items())
    return validate


def config_unique_array_rule(*, maximum=1000):
    if type(maximum) is not int or not 0 <= maximum <= 1000:
        raise ValueError("Invalid array budget")
    def validate(value):
        return isinstance(value, list) and len(value) <= maximum and all(
            not any(type(item) is type(previous) and item == previous for previous in value[:index])
            for index, item in enumerate(value))
    return validate


def config_finite_number_rule(minimum, maximum):
    import math
    def finite(value):
        return type(value) is int or (type(value) is float and math.isfinite(value))
    if not finite(minimum) or not finite(maximum) or minimum > maximum:
        raise ValueError("Invalid number bounds")
    return lambda value: finite(value) and minimum <= value <= maximum
