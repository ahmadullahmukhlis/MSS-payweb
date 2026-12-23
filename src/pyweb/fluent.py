"""Laravel-inspired explicit fluent access to detached application data."""
from collections.abc import Mapping
from copy import deepcopy

class Fluent:
    def __init__(self, values=None):
        if values is not None and (not isinstance(values,Mapping) or any(not isinstance(k,str) or not k for k in values)):
            raise TypeError('Expected named mapping')
        self._values=deepcopy(dict(values or {}))

    def all(self):
        return deepcopy(self._values)

    def get(self,key,default=None):
        return deepcopy(self._values.get(key,default))

    def has(self,key):
        return key in self._values

    def require(self,key):
        if key not in self._values:
            raise KeyError(key)
        return self.get(key)

    def with_value(self,key,value):
        return self.merge({key:value})

    def merge(self,values):
        if not isinstance(values,Mapping):
            raise TypeError('Expected mapping')
        return Fluent({**self._values,**values})

    def without(self,*keys):
        return Fluent({k:v for k,v in self._values.items() if k not in keys})

    def only(self,*keys):
        return Fluent({k:self._values[k] for k in keys if k in self._values})

    def defaults(self,values):
        if not isinstance(values,Mapping):
            raise TypeError('Expected mapping')
        return Fluent({**values,**self._values})

    def when(self,condition,callback,otherwise=None):
        from .orm_tools import sync_call
        if type(condition) is not bool or not callable(callback) or (otherwise is not None and not callable(otherwise)):
            raise TypeError('Invalid fluent condition')
        action=callback if condition else otherwise
        if action is None: return self
        result=sync_call(action,self)
        if not isinstance(result,Fluent): raise TypeError('Expected Fluent result')
        return result

    def keys(self):
        return tuple(self._values)

    def has_all(self,*keys):
        return all(k in self._values for k in keys)

    def has_any(self,*keys):
        return any(k in self._values for k in keys)

    def get_path(self,path,default=None):
        from .collections import data_get
        return deepcopy(data_get(self._values,path,default))

    def has_path(self,path):
        from .collections import data_get
        missing=object()
        return data_get(self._values,path,missing) is not missing

    def map_values(self,fn):
        from .orm_tools import sync_call
        return Fluent({k:sync_call(fn,deepcopy(v)) for k,v in self._values.items()})

    def filter(self,predicate):
        from .orm_tools import sync_call
        return Fluent({k:v for k,v in self._values.items() if sync_call(predicate,k,deepcopy(v)) is True})

    def rename(self,old,new):
        if old not in self._values: raise KeyError(old)
        if new!=old and new in self._values: raise ValueError('Duplicate key')
        return Fluent({new if k==old else k:v for k,v in self._values.items()})

    def unless(self,condition,callback,otherwise=None):
        if type(condition) is not bool: raise TypeError('Expected boolean')
        return self.when(not condition,callback,otherwise)

    def partition(self,predicate):
        from .orm_tools import sync_call
        yes={};no={}
        for k,v in self._values.items():
            match=sync_call(predicate,k,deepcopy(v))
            if type(match) is not bool: raise TypeError('Expected boolean predicate')
            (yes if match else no)[k]=v
        return Fluent(yes),Fluent(no)

    def map_keys(self,callback):
        from .orm_tools import sync_call
        result={}
        for k,v in self._values.items():
            name=sync_call(callback,k)
            if not isinstance(name,str) or not name or name in result: raise ValueError('Invalid mapped key')
            result[name]=v
        return Fluent(result)

    def update(self,key,callback):
        from .orm_tools import sync_call
        return self.with_value(key,sync_call(callback,self.require(key)))

    def merge_recursive(self,values):
        if not isinstance(values,Mapping): raise TypeError('Expected mapping')
        def merge(a,b,depth=0):
            if depth>32: raise ValueError('Merge depth exceeded')
            result=dict(a)
            for k,v in b.items():
                if not isinstance(k,str) or not k: raise ValueError('Invalid key')
                result[k]=merge(result[k],v,depth+1) if isinstance(result.get(k),Mapping) and isinstance(v,Mapping) else v
            return result
        return Fluent(merge(self._values,values))

    def diff(self,other):
        if not isinstance(other,Fluent): raise TypeError('Expected Fluent')
        return {'added':tuple(k for k in other.keys() if not self.has(k)),'removed':tuple(k for k in self.keys() if not other.has(k)),'changed':tuple(k for k in self.keys() if other.has(k) and self._values[k]!=other._values[k])}

    def set_if_missing(self,key,value):
        return self if self.has(key) else self.with_value(key,value)

    def sorted_keys(self,*,reverse=False):
        if type(reverse) is not bool: raise ValueError('Expected boolean')
        return Fluent({k:self._values[k] for k in sorted(self._values,reverse=reverse)})

    def chunk(self,size):
        if type(size) is not int or not 1<=size<=1000: raise ValueError('Invalid chunk size')
        keys=self.keys()
        return tuple(self.only(*keys[i:i+size]) for i in range(0,len(keys),size))

    def transform(self,callback):
        from .orm_tools import sync_call
        return Fluent(sync_call(callback,self.all()))

    def validate(self,rules):
        from .validation import Validator
        return Fluent(Validator(rules,reject_unknown=True).validate(self.all()))

    def to_json(self,*,maximum=65536):
        from .json_serialization import dumps
        if type(maximum) is not int or not 1<=maximum<=1048576: raise ValueError('Invalid budget')
        raw=dumps(self.all())
        if len(raw.encode())>maximum: raise ValueError('JSON exceeds budget')
        return raw

    def values(self):
        """Return detached values in insertion order."""
        return tuple(self.all().values())

    def items(self):
        return tuple(self.all().items())

    def count(self):
        return len(self._values)

    def is_empty(self):
        return not self._values

    def missing_keys(self, *keys):
        return tuple(k for k in dict.fromkeys(keys) if not self.has(k))

    def require_all(self, *keys):
        """Return a detached mapping, rejecting missing keys."""
        return {k: self.require(k) for k in keys}

    def overlay_existing(self, values):
        """Update existing keys only; reject accidental new fields."""
        if not isinstance(values, Mapping):
            raise TypeError("Expected mapping")
        if self.missing_keys(*values):
            raise KeyError("Unknown overlay key")
        return self.merge(values)

    def without_none(self):
        return Fluent({k: v for k, v in self._values.items() if v is not None})

    def select_ordered(self, *keys):
        """Project present keys in caller-supplied order."""
        return Fluent({k: self._values[k] for k in keys if k in self._values})

    def intersection(self, other):
        """Keep keys whose values match another Fluent exactly in type and value."""
        if not isinstance(other, Fluent):
            raise TypeError("Expected Fluent")
        return Fluent({k: v for k, v in self._values.items()
                       if k in other._values and type(v) is type(other._values[k])
                       and v == other._values[k]})

    def with_path(self,path,value):
        from .support_mapping_path_mutation import path_set
        return Fluent(path_set(self._values,path,value))

    def without_path(self,path):
        from .support_mapping_path_mutation import path_remove
        return Fluent(path_remove(self._values,path))

    def require_path(self,path):
        from .support_mapping_path_mutation import path_require
        return deepcopy(path_require(self._values,path))

    def update_path(self,path,callback):
        from .orm_tools import sync_call
        if not callable(callback): raise TypeError("Expected callback")
        return self.with_path(path,sync_call(callback,self.require_path(path)))

    def compare_and_set(self,key,expected,value,*,strict=False):
        if type(strict) is not bool: raise TypeError('Expected boolean')
        if not self.has(key):
            if strict: raise KeyError(key)
            return None
        current=self._values[key]
        if type(current) is type(expected) and current==expected: return self.with_value(key,value)
        if strict: raise ValueError('Unexpected current value')
        return None

    def pop(self,key):
        return self.require(key),self.without(key)

    def map_entries(self,callback):
        from .orm_tools import sync_call
        if not callable(callback): raise TypeError("Expected callback")
        result={}
        for key,value in self.items():
            entry=sync_call(callback,key,value)
            if not isinstance(entry,(tuple,list)) or len(entry)!=2:
                raise ValueError("Expected key and value")
            name,item=entry
            if not isinstance(name,str) or not name or name in result:
                raise ValueError("Invalid mapped key")
            result[name]=item
        return Fluent(result)

    def require_types(self,types):
        if not isinstance(types,Mapping) or any(not isinstance(t,type) for t in types.values()):
            raise TypeError("Expected type mapping")
        for key,kind in types.items():
            if type(self.require(key)) is not kind:
                raise TypeError("Unexpected field type")
        return self

    def reject_unknown(self,*allowed):
        if any(k not in allowed for k in self._values):
            raise ValueError("Unexpected field")
        return self

    def map_selected(self,callbacks):
        from .orm_tools import sync_call
        if not isinstance(callbacks,Mapping) or any(not callable(fn) for fn in callbacks.values()):
            raise TypeError("Expected callback mapping")
        selected=self.require_all(*callbacks)
        return self.merge({key:sync_call(fn,selected[key]) for key,fn in callbacks.items()})

    def with_values(self,values):
        if not isinstance(values,Mapping) or len(values)>1000:
            raise ValueError("Invalid value mapping")
        return self.merge(values)

    def require_type(self,key,expected):
        if expected not in (str,int,float,bool,list,dict,tuple,type(None)):
            raise ValueError("Unsupported value type")
        value=self.require(key)
        if type(value) is not expected:
            raise TypeError("Unexpected value type")
        return value

    def update_many(self,callbacks):
        from .orm_tools import sync_call
        if not isinstance(callbacks,Mapping) or len(callbacks)>1000 or any(k not in self._values or not callable(fn) for k,fn in callbacks.items()):
            raise ValueError("Invalid update mapping")
        return self.merge({k:sync_call(fn,self.get(k)) for k,fn in callbacks.items()})

    def map_items(self,callback):
        from .orm_tools import sync_call
        if not callable(callback):
            raise TypeError("Expected callback")
        result={}
        for key,value in self.items():
            pair=sync_call(callback,key,value)
            if not isinstance(pair,(tuple,list)) or len(pair)!=2 or not isinstance(pair[0],str) or not pair[0] or pair[0] in result:
                raise ValueError("Invalid mapped item")
            result[pair[0]]=pair[1]
        return Fluent(result)

    def rename_many(self,names):
        if not isinstance(names,Mapping) or len(names)>1000 or any(k not in self._values or not isinstance(v,str) or not v for k,v in names.items()):
            raise ValueError("Invalid rename mapping")
        return self.map_items(lambda k,v:(names.get(k,k),v))

    def group_by(self,selector):
        from .orm_tools import sync_call
        if not callable(selector):
            raise TypeError("Expected selector")
        result={}
        for k,v in self.items():
            group=sync_call(selector,k,v)
            if not isinstance(group,str) or not group:
                raise ValueError("Invalid group")
            result.setdefault(group,{})[k]=v
        return {k:Fluent(v) for k,v in result.items()}

    def reject(self,predicate):
        from .orm_tools import sync_call
        if not callable(predicate):
            raise TypeError("Expected predicate")
        def keep(k,v):
            result=sync_call(predicate,k,v)
            if type(result) is not bool:
                raise TypeError("Expected boolean predicate")
            return not result
        return self.filter(keep)

    def reduce(self,callback,initial):
        from .orm_tools import sync_call
        if not callable(callback):
            raise TypeError("Expected reducer")
        result=initial
        for k,v in self.items():
            result=sync_call(callback,result,k,v)
        return result
