"""Typed input access after parsing an untrusted JSON object."""
from collections.abc import Mapping
from copy import deepcopy
import math

class RequestInput:
    def __init__(self,values):
        if not isinstance(values,Mapping) or len(values)>1000 or any(not isinstance(k,str) or not k for k in values):
            raise ValueError('Expected named input object')
        self._values=deepcopy(dict(values))

    def all(self):
        return deepcopy(self._values)

    @staticmethod
    def _validate_key(key):
        if not isinstance(key,str) or not key:
            raise ValueError("Expected named input key")

    def input(self,key,default=None):
        self._validate_key(key)
        return deepcopy(self._values.get(key,default))

    def has(self,key):
        self._validate_key(key)
        return key in self._values

    def filled(self,key):
        self._validate_key(key)
        value=self._values.get(key)
        return value is not None and (bool(value.strip()) if isinstance(value,str) else bool(value) if isinstance(value,(list,dict)) else True)

    def only(self,*keys):
        if len(keys)>1000:raise ValueError("Invalid field selection")
        for key in keys:self._validate_key(key)
        return {key:deepcopy(self._values[key]) for key in dict.fromkeys(keys) if key in self._values}

    def except_keys(self,*keys):
        if len(keys)>1000:raise ValueError("Invalid field selection")
        for key in keys:self._validate_key(key)
        excluded=set(keys)
        return {k:deepcopy(v) for k,v in self._values.items() if k not in excluded}

    def string(self,key,default=''):
        value=self.input(key,default)
        if not isinstance(value,str): raise ValueError('Expected string input')
        return value

    def integer(self,key,default=0):
        from .attribute_casts import integer
        return integer(self.input(key,default))

    def boolean(self,key,default=False):
        value=self.input(key,default)
        if type(value) is bool: return value
        if type(value) is int and value in (0,1): return bool(value)
        if isinstance(value,str) and value.lower() in ('true','false','1','0','yes','no','on','off'):
            return value.lower() in ('true','1','yes','on')
        raise ValueError('Expected boolean input')

    def array(self,key,default=None):
        value=self.input(key,[] if default is None else default)
        if not isinstance(value,list): raise ValueError('Expected array input')
        return value

    def has_all(self,*keys):
        if len(keys)>1000:raise ValueError("Invalid field group")
        for key in keys:self._validate_key(key)
        return all(k in self._values for k in keys)

    def has_any(self,*keys):
        if len(keys)>1000:raise ValueError("Invalid field group")
        for key in keys:self._validate_key(key)
        return any(k in self._values for k in keys)

    def missing(self,key):
        return not self.has(key)

    @staticmethod
    def _validate_path(key):
        if key is None:return None
        if isinstance(key,str):
            if not key:raise ValueError("Invalid input path")
            return key
        if not isinstance(key,(list,tuple)) or not key or len(key)>1000 or any(type(part) not in (str,int) or part=="" for part in key):
            raise ValueError("Invalid input path")
        return tuple(key)

    def path(self,key,default=None):
        from .collections import data_get
        return deepcopy(data_get(self._values,self._validate_path(key),default))

    def required(self,key):
        if not self.has(key): raise KeyError(key)
        return self.input(key)

    def floating(self,key,default=0.0):
        value=self.input(key,default)
        if type(value) not in (str,int,float): raise ValueError('Expected numeric input')
        try:result=float(value)
        except (ValueError,OverflowError):raise ValueError('Expected finite input') from None
        if not math.isfinite(result): raise ValueError('Expected finite input')
        return result

    def decimal(self,key,default='0'):
        from .model_tools import decimal
        return decimal(self.input(key,default))

    def mapping(self,key,default=None):
        value=self.input(key,{} if default is None else default)
        if not isinstance(value,Mapping): raise ValueError('Expected object input')
        return dict(value)

    def date(self,key):
        from datetime import date
        value=self.string(key)
        result=date.fromisoformat(value)
        if result.isoformat()!=value: raise ValueError('Expected ISO date')
        return result

    def uuid(self,key):
        from uuid import UUID
        return UUID(self.string(key))

    def enum(self,key,choices):
        if not isinstance(choices,(tuple,list)) or not 1<=len(choices)<=1000: raise ValueError('Invalid choices')
        v=self.required(key)
        if not any(type(v) is type(c) and v==c for c in choices): raise ValueError('Invalid choice')
        return v

    def instant(self,key):
        from datetime import datetime,timezone
        v=datetime.fromisoformat(self.string(key))
        if v.utcoffset() is None: raise ValueError('Expected aware instant')
        return v.astimezone(timezone.utc)

    def integer_range(self,key,minimum,maximum):
        from .validation_numeric import integer_between
        v=self.required(key)
        if not integer_between(v,minimum,maximum): raise ValueError('Input outside range')
        return int(self.decimal(key))

    def string_array(self,key,*,maximum=1000):
        if type(maximum) is not int or not 0<=maximum<=1000:raise ValueError('Invalid string array')
        v=self.array(key)
        if len(v)>maximum or any(not isinstance(x,str) for x in v):raise ValueError('Invalid string array')
        return v

    def record_array(self,key,*,maximum=1000):
        if type(maximum) is not int or not 0<=maximum<=1000:raise ValueError('Invalid record array')
        v=self.array(key)
        if len(v)>maximum or any(not isinstance(x,dict) or len(x)>1000 or any(not isinstance(k,str) or not k for k in x) for x in v):raise ValueError('Invalid record array')
        return v

    def trimmed(self,key,*,minimum=0,maximum=4096):
        from .validation_unicode_text import text_length
        v=self.string(key).strip()
        if not text_length(v,minimum=minimum,maximum=maximum): raise ValueError('Invalid text length')
        return v

    def nullable(self,key,cast):
        if not callable(cast): raise TypeError('Expected cast')
        v=self.required(key)
        if v is None: return None
        from .orm_tools import sync_call
        return sync_call(cast,v)

    def require_fields(self,*keys):
        if len(keys)>1000 or any(not isinstance(k,str) or not k for k in keys) or len(set(keys))!=len(keys):
            raise ValueError('Invalid field selection')
        return {k:self.required(k) for k in keys}

    def uuid_version(self,key,version=4):
        from .validation_uuid_versions import valid_uuid
        v=self.string(key)
        if not valid_uuid(v,versions=(version,)): raise ValueError('Invalid UUID version')
        return self.uuid(key)

    def nested(self,key):
        return RequestInput(self.mapping(key))

    def required_nested(self, key):
        """Return an isolated nested input object, rejecting absent or non-object values."""
        return RequestInput(self.required_object(key))

    def validated_nested(self, key, rules, *, reject_unknown=True):
        """Validate a required nested object using the shared Validator contract."""
        from .validation import Validator, ValidationError
        self._validate_key(key)
        validator=Validator(rules, reject_unknown=reject_unknown)
        try:
            nested=self.required_nested(key)
        except KeyError as exc:
            raise ValidationError({key:["Field is required."]}) from exc
        except ValueError as exc:
            raise ValidationError({key:["Must be an object."]}) from exc
        try:
            return RequestInput(validator.validate(nested.all()))
        except ValidationError as exc:
            raise ValidationError({f"{key}.{field}": messages for field, messages in exc.errors.items()}) from exc


    def strict_integer(self,key):
        value=self.required(key)
        if type(value) is not int: raise ValueError('Expected integer')
        return value

    def strict_boolean(self,key):
        value=self.required(key)
        if type(value) is not bool: raise ValueError('Expected boolean')
        return value

    def ip_address(self,key):
        from ipaddress import ip_address
        value=self.string(key)
        if '%' in value: raise ValueError('Scoped addresses are unsupported')
        return ip_address(value)

    def ip_network(self,key):
        from ipaddress import ip_network
        value=self.string(key)
        if '/' not in value or '%' in value: raise ValueError('Expected network CIDR')
        return ip_network(value,strict=True)

    def clock_time(self,key):
        from datetime import time
        import re
        value=self.string(key)
        if not re.fullmatch(r'[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?',value): raise ValueError('Expected local ISO time')
        return time.fromisoformat(value)

    def nonempty_string(self,key,*,maximum=4096):
        return self.trimmed(key,minimum=1,maximum=maximum)

    def integer_array(self,key,*,maximum=1000):
        if type(maximum) is not int or not 0<=maximum<=1000:raise ValueError('Invalid integer array')
        values=self.required(key)
        if not isinstance(values,list) or len(values)>maximum or any(type(x) is not int for x in values): raise ValueError('Invalid integer array')
        return values

    def boolean_array(self,key,*,maximum=1000):
        if type(maximum) is not int or not 0<=maximum<=1000:raise ValueError('Invalid boolean array')
        values=self.required(key)
        if not isinstance(values,list) or len(values)>maximum or any(type(x) is not bool for x in values): raise ValueError('Invalid boolean array')
        return values

    def nested_array(self,key,*,maximum=100):
        return tuple(RequestInput(row) for row in self.record_array(key,maximum=maximum))

    def relative_path(self,key):
        from pathlib import PurePosixPath
        value=self.string(key)
        if not value or len(value)>1024 or any(c in value for c in (chr(92),':')) or any(ord(c)<32 or ord(c)==127 for c in value) or any(p in ('','.','..') for p in value.split('/')): raise ValueError('Invalid relative path')
        return PurePosixPath(value)

    def keys(self):
        return tuple(self._values)

    def missing_keys(self, *keys):
        return tuple(key for key in keys if not self.has(key))

    def filled_all(self, *keys):
        if len(keys)>1000:raise ValueError("Invalid field group")
        for key in keys:self._validate_key(key)
        return all(self.filled(key) for key in keys)

    def filled_any(self, *keys):
        if len(keys)>1000:raise ValueError("Invalid field group")
        for key in keys:self._validate_key(key)
        return any(self.filled(key) for key in keys)

    def is_empty(self):
        return not self._values

    def count(self):
        return len(self._values)

    def has_path(self, key):
        from .collections import data_get
        missing=object()
        return data_get(self._values,self._validate_path(key),missing) is not missing

    def required_path(self, key):
        from .collections import data_get
        missing=object()
        value=data_get(self._values,self._validate_path(key),missing)
        if value is missing: raise KeyError(key)
        return deepcopy(value)

    def with_defaults(self, defaults):
        fallback=RequestInput(defaults)
        return RequestInput({**fallback.all(),**self.all()})

    def project_paths(self, *paths):
        if len(paths)>1000 or any(not isinstance(path,str) or not path for path in paths): raise ValueError('Invalid path selection')
        return {path:self.required_path(path) for path in dict.fromkeys(paths) if self.has_path(path)}

    def strict_string(self, key):
        value = self.required(key)
        if type(value) is not str:
            raise ValueError("Expected string")
        return value

    def strict_float(self, key):
        value = self.required(key)
        if type(value) is not float or not math.isfinite(value):
            raise ValueError("Expected finite float")
        return value

    def is_null(self, key):
        return self.has(key) and self._values[key] is None

    def non_null(self, key):
        value = self.required(key)
        if value is None:
            raise ValueError("Expected non-null field")
        return value

    def reject_unknown(self, *allowed):
        if len(allowed)>1000:raise ValueError("Invalid field group")
        for key in allowed:self._validate_key(key)
        unknown = tuple(key for key in self.keys() if key not in allowed)
        if unknown:
            raise ValueError("Unknown input fields")
        return self

    def exactly_one_of(self, *keys):
        present = tuple(key for key in self._checked_field_group(keys) if self.has(key))
        if len(present) != 1:
            raise ValueError("Expected exactly one field")
        return present[0], self.required(present[0])

    def distinct_string_array(self, key, *, maximum=1000):
        values = self.string_array(key, maximum=maximum)
        if len(set(values)) != len(values):
            raise ValueError("Duplicate input values")
        return values

    def positive_integer(self, key):
        value = self.strict_integer(key)
        if value <= 0:
            raise ValueError("Expected positive integer")
        return value

    def string_bytes(self, key, *, maximum=4096):
        if type(maximum) is not int or not 0 <= maximum <= 1048576:
            raise ValueError("Invalid byte budget")
        value = self.strict_string(key)
        if len(value)>maximum:raise ValueError("Input exceeds byte budget")
        try:encoded=value.encode("utf-8")
        except UnicodeEncodeError:raise ValueError("Expected valid UTF-8 input") from None
        if len(encoded)>maximum:
            raise ValueError("Input exceeds byte budget")
        return value

    def validated(self, rules):
        from .validation import Validator
        return RequestInput(Validator(rules, reject_unknown=True).validate(self.all()))

    def required_array(self, key, *, maximum=1000):
        """Require an explicitly supplied bounded JSON array."""
        if type(maximum) is not int or not 0 <= maximum <= 1000:
            raise ValueError("Invalid array budget")
        value = self.required(key)
        if not isinstance(value, list) or len(value) > maximum:
            raise ValueError("Expected bounded array")
        return value

    def required_object(self, key):
        """Require an explicitly supplied object with valid named keys."""
        value = self.required(key)
        return RequestInput(value).all()

    def finite_number(self, key):
        """Accept JSON integers or finite floats without coercion."""
        value = self.required(key)
        if type(value) not in (int, float) or (type(value) is float and not math.isfinite(value)):
            raise ValueError("Expected finite JSON number")
        return value

    def number_array(self, key, *, maximum=1000):
        values = self.required_array(key, maximum=maximum)
        if any(type(value) not in (int, float) or
               (type(value) is float and not math.isfinite(value)) for value in values):
            raise ValueError("Expected finite JSON numbers")
        return values

    def uuid_array(self, key, *, maximum=1000):
        from uuid import UUID
        values = self.required_array(key, maximum=maximum)
        if any(not isinstance(value, str) or len(value) != 36 for value in values):
            raise ValueError("Expected canonical UUID strings")
        try:
            result = [UUID(value) for value in values]
        except ValueError:
            raise ValueError("Expected canonical UUID strings") from None
        if any(str(parsed) != value.lower() for parsed, value in zip(result, values)):
            raise ValueError("Expected canonical UUID strings")
        return result

    def nullable_string(self, key):
        value = self.required(key)
        if value is not None and not isinstance(value, str):
            raise ValueError("Expected string or null")
        return value

    @staticmethod
    def _checked_field_group(keys):
        if not keys or len(keys) > 1000 or any(not isinstance(key, str) or not key for key in keys):
            raise ValueError("Invalid field group")
        return tuple(dict.fromkeys(keys))

    def require_all_or_none(self, *keys):
        keys = self._checked_field_group(keys)
        selected = self.only(*keys)
        if selected and len(selected) != len(keys):
            raise ValueError("Expected all or none of the fields")
        return selected

    def at_least_one_of(self, *keys):
        selected = self.only(*self._checked_field_group(keys))
        if not selected:
            raise ValueError("Expected at least one field")
        return selected

    def forbid_fields(self, *keys):
        if self.has_any(*self._checked_field_group(keys)):
            raise ValueError("Prohibited input field")
        return self

    def nonnegative_integer(self, key):
        value = self.strict_integer(key)
        if value < 0:
            raise ValueError("Expected nonnegative integer")
        return value


    def currency_code(self,key):
        from .attribute_casts import currency_code
        return currency_code(self.required(key))

    def country_code(self,key):
        from .attribute_casts import country_code
        return country_code(self.required(key))

    def http_status(self,key):
        from .attribute_casts import http_status
        return http_status(self.required(key))

    def port(self,key):
        from .attribute_casts import port_number
        return port_number(self.required(key))

    def slug(self,key):
        import re
        value=self.strict_string(key)
        if len(value)>255 or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*",value): raise ValueError("Invalid slug")
        return value

    def sha256_digest(self,key):
        import re
        value=self.strict_string(key)
        if not re.fullmatch(r"[0-9a-fA-F]{64}",value): raise ValueError("Invalid digest")
        return value.lower()

    def timezone(self,key):
        from zoneinfo import ZoneInfo,ZoneInfoNotFoundError
        value=self.strict_string(key)
        if not 1<=len(value)<=128: raise ValueError("Invalid timezone")
        try: return ZoneInfo(value)
        except (ZoneInfoNotFoundError,ValueError): raise ValueError("Unknown timezone") from None

    def basis_points(self,key):
        value=self.strict_integer(key)
        if not 0<=value<=10000: raise ValueError("Invalid basis points")
        return value

    def non_null_fields(self,*keys):
        keys=self._checked_field_group(keys)
        return {k:self.non_null(k) for k in keys}

    def without_nulls(self):
        return RequestInput({k:v for k,v in self._values.items() if v is not None})

    def merge(self, values):
        """Return an independent input snapshot with supplied values taking precedence."""
        incoming = RequestInput(values)
        return RequestInput({**self._values, **incoming._values})

    def merge_if_missing(self, values):
        """Fill absent keys only; explicitly supplied nulls remain untouched."""
        return self.with_defaults(values)

    def replace(self, values):
        """Replace the entire input payload without mutating the original."""
        return RequestInput(values)

    def when_filled(self, key, callback, otherwise=None):
        """Invoke the selected synchronous callback with an isolated value."""
        return self._when_input(self.filled(key), key, callback, otherwise)

    def when_missing(self, key, callback, otherwise=None):
        """Invoke a synchronous callback when the selected key is absent."""
        return self._when_input(self.missing(key), key, callback, otherwise)

    def _when_input(self, condition, key, callback, otherwise):
        from inspect import isawaitable, iscoroutine
        if not isinstance(key, str) or not key:
            raise ValueError("Invalid input key")
        if not callable(callback) or (otherwise is not None and not callable(otherwise)):
            raise TypeError("Expected input callback")
        selected = callback if condition else otherwise
        if selected is None:
            return self
        result = selected(self.input(key))
        if isawaitable(result):
            if iscoroutine(result):
                result.close()
            raise TypeError("Expected synchronous input callback")
        return result

    def rename_fields(self, aliases):
        """Rename top-level keys simultaneously, rejecting collisions."""
        if not isinstance(aliases, Mapping) or len(aliases) > 1000 or any(
                not isinstance(k, str) or not k or not isinstance(v, str) or not v
                for k, v in aliases.items()):
            raise ValueError("Invalid field aliases")
        result = {}
        for key, value in self._values.items():
            target = aliases.get(key, key)
            if target in result:
                raise ValueError("Input field collision")
            result[target] = value
        return RequestInput(result)

    def transform_fields(self, callbacks):
        """Transform explicitly supplied fields with synchronous callbacks."""
        from .orm_tools import sync_call
        if not isinstance(callbacks, Mapping) or len(callbacks) > 1000 or any(
                not isinstance(k, str) or not k or not callable(fn)
                for k, fn in callbacks.items()):
            raise ValueError("Invalid field transformations")
        prepared = tuple(callbacks.items())
        result = self.all()
        for key, callback in prepared:
            if key in result:
                result[key] = sync_call(callback, result[key])
        return RequestInput(result)

    def without_fields(self, *keys):
        """Return an independent request snapshot excluding selected fields."""
        return RequestInput(self.except_keys(*self._checked_field_group(keys)))

    def filter_fields(self, predicate):
        """Select fields using a synchronous boolean predicate on key and value."""
        from .orm_tools import sync_call
        if not callable(predicate):
            raise TypeError("Expected field predicate")
        result = {}
        for key, value in self.all().items():
            decision = sync_call(predicate, key, deepcopy(value))
            if type(decision) is not bool:
                raise TypeError("Field predicate must return bool")
            if decision:
                result[key] = value
        return RequestInput(result)

    def partition_fields(self, *keys):
        """Split an input snapshot into selected and remaining fields."""
        selected = self._checked_field_group(keys)
        return RequestInput(self.only(*selected)), self.without_fields(*selected)


    @staticmethod
    def _pointer_parts(pointer):
        import re
        if not isinstance(pointer, str) or len(pointer) > 4096 or (
                pointer and not pointer.startswith("/")) or re.search(r"~(?![01])", pointer):
            raise ValueError("Invalid JSON Pointer")
        parts=pointer[1:].split("/") if pointer else []
        if len(parts)>128:raise ValueError("JSON Pointer depth exceeded")
        return parts

    def json_pointer(self, pointer):
        """Resolve RFC 6901 pointers, distinguishing missing values from null."""
        import re
        value=self._values
        for part in self._pointer_parts(pointer):
            token = part.replace("~1", "/").replace("~0", "~")
            if isinstance(value, dict) and token in value:
                value = value[token]
            elif isinstance(value, list) and re.fullmatch(r"0|[1-9][0-9]{0,9}", token) and int(token) < len(value):
                value = value[int(token)]
            else:
                raise KeyError(pointer)
        return deepcopy(value)



    def validated_records(self, key, rules, *, maximum=100, reject_unknown=True):
        """Validate every record in a required array with indexed error paths."""
        from .validation import Validator
        validator = Validator(rules, reject_unknown=reject_unknown)
        records = validator.validate_array_at(self.all(), key, maximum=maximum)
        return tuple(RequestInput(record) for record in records)



    def select_pointers(self, pointers, *, maximum=100):
        """Project exact JSON Pointer paths into an isolated mapping."""
        if type(maximum) is not int or not 1 <= maximum <= 1000:
            raise ValueError("Invalid projection budget")
        if not isinstance(pointers, (list, tuple)) or len(pointers)>maximum or any(
                not isinstance(p,str) for p in pointers) or len(set(pointers)) != len(pointers):
            raise ValueError("Invalid pointer selection")
        pointers=tuple(pointers)
        for pointer in pointers:self._pointer_parts(pointer)
        return {pointer:self.json_pointer(pointer) for pointer in pointers}



    def diff_fields(self, other):
        """Describe top-level input changes without returning field values."""
        from .json_serialization import json_equal
        if not isinstance(other, RequestInput):
            other = RequestInput(other)
        before, after = self.all(), other.all()
        return {"added": tuple(k for k in after if k not in before),
                "removed": tuple(k for k in before if k not in after),
                "modified": tuple(k for k in before if k in after and not json_equal(before[k],after[k]))}



    def pointer_states(self, pointers, *, maximum=100):
        """Distinguish absent, null and supplied nested values."""
        if type(maximum) is not int or not 1<=maximum<=1000:
            raise ValueError("Invalid pointer budget")
        if not isinstance(pointers,(tuple,list)) or len(pointers)>maximum or any(
                not isinstance(p,str) for p in pointers) or len(set(pointers))!=len(pointers):
            raise ValueError("Invalid pointer selection")
        result={}
        for pointer in pointers:
            try:
                value=self.json_pointer(pointer)
            except KeyError:
                result[pointer]="missing"
            else:
                result[pointer]="null" if value is None else "present"
        return result



def patch_field_policy(schema):
    if not isinstance(schema,Mapping) or len(schema)>1000: raise ValueError('Invalid patch schema')
    result={}
    for k,v in schema.items():
        if not isinstance(k,str) or not k or not isinstance(v,Mapping) or set(v)-{'type','nullable','required'} or not isinstance(v.get('type'),type) or any(type(v.get(flag,False)) is not bool for flag in ('nullable','required')): raise ValueError('Invalid patch field')
        result[k]=(v['type'],v.get('nullable',False),v.get('required',False))
    return result

def patch_input_states(data,schema):
    rules=patch_field_policy(schema); values=RequestInput(data)
    values.reject_unknown(*rules)
    return {k:'missing' if not values.has(k) else 'null' if values.is_null(k) else 'present' for k in rules}

def patch_input_validate(data,schema):
    rules=patch_field_policy(schema);values=RequestInput(data);values.reject_unknown(*rules)
    for k,(kind,nullable,required) in rules.items():
        if not values.has(k):
            if required: raise ValueError('Missing patch field')
            continue
        v=values.required(k)
        if (v is None and not nullable) or (v is not None and type(v) is not kind): raise ValueError('Invalid patch value')
    return values.all()

def patch_input_apply(current,data,schema):
    original=RequestInput(current).all();original.update(patch_input_validate(data,schema))
    return original

def patch_input_changed(current,data,schema):
    old=RequestInput(current);changes=patch_input_validate(data,schema)
    return {k:v for k,v in changes.items() if not old.has(k) or type(old.input(k)) is not type(v) or old.input(k)!=v}

def patch_input_nulls(data,schema):
    return tuple(k for k,v in patch_input_validate(data,schema).items() if v is None)

def patch_input_restrict(data,schema,allowed):
    changes=patch_input_validate(data,schema)
    if not isinstance(allowed,(list,tuple,set,frozenset)) or len(allowed)>1000 or any(not isinstance(k,str) or not k for k in allowed): raise ValueError('Invalid patch allowlist')
    if set(changes)-set(allowed): raise PermissionError('Patch field denied')
    return changes

def patch_input_merge(first,second,schema):
    a=patch_input_validate(first,schema);b=patch_input_validate(second,schema)
    return {**a,**b}

def patch_input_preview(current,data,schema):
    changed=patch_input_changed(current,data,schema)
    return {'changed':tuple(changed),'nulls':tuple(k for k,v in changed.items() if v is None),'count':len(changed)}

def patch_input_commit(current,data,schema,save,*,expected_version):
    from .orm_tools import sync_call
    if type(expected_version) is not int or expected_version<0 or not callable(save): raise ValueError('Invalid update contract')
    changes=patch_input_changed(current,data,schema)
    if not changes: return False
    if sync_call(save,expected_version,changes) is not True: raise RuntimeError('Concurrent update conflict')
    return True
