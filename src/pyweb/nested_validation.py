"""Explicit nested request schemas, array-item rules and indexed validation errors."""
from collections.abc import Mapping
from dataclasses import dataclass
import re
from itertools import islice
from fastapi import HTTPException
from .validation import Validator, ValidationError, Rule

MISSING=object()
NAME=re.compile(r'[A-Za-z_][A-Za-z0-9_-]{0,79}\Z')


@dataclass(frozen=True)
class Field:
    rules: object
    required: bool=True
    nullable: bool=False


@dataclass(frozen=True)
class Object:
    fields: Mapping
    required: bool=True
    nullable: bool=False
    reject_unknown: bool=True


@dataclass(frozen=True)
class Each:
    item: object
    required: bool=True
    nullable: bool=False
    min_items: int=0
    max_items: int=100
    distinct: bool=False
    distinct_by: str | None=None
    ignore_case: bool=False


def _compile(node,depth=0,budget=None):
    if budget is None:budget=[10000]
    budget[0]-=1
    if budget[0]<0:raise ValueError('Schema node budget exceeded')
    if depth>12:raise ValueError('Schema nesting limit exceeded')
    if not isinstance(node,(Field,Object,Each)):
        raise TypeError('Expected Field, Object or Each')
    if type(node.required) is not bool or type(node.nullable) is not bool:
        raise TypeError('Expected boolean field flags')
    if isinstance(node,Field):
        rules=node.rules.split('|',100) if isinstance(node.rules,str) else tuple(islice(node.rules,101))
        if len(rules)>100:raise ValueError('Schema rule budget exceeded')
        if any(rule in ('required','sometimes','nullable') for rule in rules):
            raise ValueError('Use Field required/nullable flags instead')
        return ('field',node.required,node.nullable,Validator({'value':rules}))
    if isinstance(node,Object):
        if not isinstance(node.fields,Mapping) or len(node.fields)>100 or type(node.reject_unknown) is not bool:
            raise ValueError('Invalid object schema')
        fields={}
        for name,child in node.fields.items():
            if not isinstance(name,str) or not NAME.fullmatch(name):raise ValueError('Invalid schema field')
            fields[name]=_compile(child,depth+1,budget)
        return ('object',node.required,node.nullable,(fields,node.reject_unknown))
    if (type(node.min_items) is not int or type(node.max_items) is not int or
        not 0<=node.min_items<=node.max_items<=1000):
        raise ValueError('Invalid array length constraints')
    if type(node.distinct) is not bool or type(node.ignore_case) is not bool:
        raise ValueError('Invalid distinct policy')
    if node.distinct_by is not None:
        if (not isinstance(node.distinct_by,str) or not isinstance(node.item,Object)
                or not isinstance(node.item.fields,Mapping)
                or not isinstance(node.item.fields.get(node.distinct_by),Field)
                or node.distinct):
            raise ValueError('Expected one distinct object field')
    if node.distinct and not isinstance(node.item,Field):
        raise ValueError('Scalar distinct requires Field items')
    if node.ignore_case and not (node.distinct or node.distinct_by is not None):
        raise ValueError('Case policy requires distinct validation')
    return ('array',node.required,node.nullable,(_compile(node.item,depth+1,budget),
            node.min_items,node.max_items,node.distinct,node.distinct_by,node.ignore_case))


class NestedValidator:
    def __init__(self,schema,*,max_nodes=5000,max_errors=100,messages=None,max_schema_nodes=10000):
        if not isinstance(schema,Object):raise TypeError('Root must be an Object schema')
        if type(max_nodes) is not int or not 1<=max_nodes<=100000:
            raise ValueError('Invalid node budget')
        if type(max_errors) is not int or not 1<=max_errors<=1000:
            raise ValueError('Invalid error budget')
        if type(max_schema_nodes) is not int or not 1<=max_schema_nodes<=100000:
            raise ValueError('Invalid schema node budget')
        self.schema=_compile(schema,budget=[max_schema_nodes])
        self.max_nodes=max_nodes
        self.max_errors=max_errors
        if messages is not None and (not isinstance(messages,Mapping) or len(messages)>1000):
            raise ValueError('Invalid custom message inventory')
        self.messages=dict(messages or {})
        for path,message in self.messages.items():
            if not isinstance(path,str) or len(path)>1024 or not isinstance(message,str) or not 1<=len(message)<=512:
                raise ValueError('Invalid custom message')

    def validate(self,data):
        errors={}
        remaining=self.max_nodes

        def error(path,pattern,message):
            if len(errors)<self.max_errors:
                errors.setdefault(path or '_payload',[self.messages.get(path,self.messages.get(pattern,message))])

        def walk(node,value,path,pattern):
            nonlocal remaining
            remaining-=1
            if remaining<0:
                raise ValidationError({'_payload':['Validation complexity limit exceeded.']})
            kind,required,nullable,config=node
            if value is MISSING:
                if required:error(path,pattern,'Field is required.')
                return MISSING
            if value is None:
                if nullable:return None
                error(path,pattern,'Field cannot be null.')
                return MISSING
            if kind=='field':
                try:return config.validate({'value':value})['value']
                except ValidationError as exc:
                    error(path,pattern,exc.errors['value'][0])
                    return MISSING
            if kind=='object':
                fields,reject_unknown=config
                if not isinstance(value,Mapping):
                    error(path,pattern,'Must be an object.')
                    return MISSING
                if reject_unknown and any(key not in fields for key in value):
                    error(path,pattern,'Unknown fields are not allowed.')
                output={}
                for name,child in fields.items():
                    item=walk(child,value.get(name,MISSING),f'{path}.{name}' if path else name,
                        f'{pattern}.{name}' if pattern else name)
                    if item is not MISSING:output[name]=item
                return output
            item_schema,min_items,max_items,distinct,distinct_by,ignore_case=config
            if not isinstance(value,list):
                error(path,pattern,'Must be an array.')
                return MISSING
            if not min_items<=len(value)<=max_items:
                error(path,pattern,'Invalid array length.')
                return MISSING
            output=[]
            seen={}
            for index,item in enumerate(value):
                item_path=f'{path}.{index}'
                item_pattern=f'{pattern}.*'
                validated=walk(item_schema,item,item_path,item_pattern)
                if validated is MISSING:continue
                output.append(validated)
                if not (distinct or distinct_by is not None):continue
                if distinct_by is not None:
                    if not isinstance(validated,dict):continue
                    key=validated.get(distinct_by,MISSING)
                    item_path+='.'+distinct_by
                    item_pattern+='.'+distinct_by
                else:
                    key=validated
                # Optional and nullable entries do not participate.
                if key is MISSING or key is None:continue
                from math import isfinite
                if type(key) not in (str,int,float,bool) or (type(key) is float and not isfinite(key)):
                    error(item_path,item_pattern,'Expected a scalar distinct value.')
                    continue
                marker=(type(key),key.casefold() if ignore_case and isinstance(key,str) else key)
                if marker in seen:
                    first_path,first_pattern=seen[marker]
                    error(first_path,first_pattern,'Field must be distinct.')
                    error(item_path,item_pattern,'Field must be distinct.')
                else:
                    seen[marker]=(item_path,item_pattern)
            return output

        result=walk(self.schema,data,'','')
        if errors:raise ValidationError(errors)
        return result

    def validate_http(self,data):
        try:return self.validate(data)
        except ValidationError as exc:
            raise HTTPException(422,detail={'message':str(exc),'errors':exc.errors}) from None

    def errors_for(self,data):
        try: self.validate(data)
        except ValidationError as exc: return {k:list(v) for k,v in exc.errors.items()}
        return {}

    def passes(self,data):
        return not self.errors_for(data)

    def fails(self,data):
        return not self.passes(data)

    def validate_or(self,data,default=None):
        try: return self.validate(data)
        except ValidationError: return default

    def result(self,data):
        try: return {'valid':True,'data':self.validate(data),'errors':{}}
        except ValidationError as exc: return {'valid':False,'data':None,'errors':{k:list(v) for k,v in exc.errors.items()}}

    def schema_catalog(self):
        result={}
        def walk(node,path):
            kind,required,nullable,config=node
            row={'kind':kind,'required':required,'nullable':nullable}
            if kind=='array':
                row.update(min_items=config[1],max_items=config[2])
                if config[3] or config[4] is not None:
                    row.update(distinct=config[3],distinct_by=config[4],ignore_case=config[5])
            if kind=='object': row['reject_unknown']=config[1]
            result[path]=row
            if kind=='object':
                for name,child in config[0].items(): walk(child,f'{path}.{name}' if path else name)
            elif kind=='array': walk(config[0],f'{path}.*')
        walk(self.schema,'')
        return result

    def field_paths(self):
        return tuple(path for path,row in self.schema_catalog().items() if row['kind']=='field')

    def required_paths(self):
        return tuple(path for path,row in self.schema_catalog().items() if path and row['required'])

    def nullable_paths(self):
        return tuple(path for path,row in self.schema_catalog().items() if path and row['nullable'])

    def has_path(self,path):
        return isinstance(path,str) and path in self.schema_catalog()

    def describe_path(self,path):
        return self.schema_catalog()[path]

    def object_paths(self):
        return tuple(p for p,row in self.schema_catalog().items() if row['kind']=='object')

    def array_paths(self):
        return tuple(p for p,row in self.schema_catalog().items() if row['kind']=='array')

    def optional_paths(self):
        return tuple(p for p,row in self.schema_catalog().items() if p and not row['required'])

    def path_count(self):
        return len(self.schema_catalog())-1

    def unknown_paths(self,paths):
        if not isinstance(paths,(list,tuple)) or len(paths)>1000 or any(not isinstance(p,str) for p in paths): raise ValueError('Invalid path selection')
        catalog=self.schema_catalog()
        return tuple(p for p in paths if p not in catalog)

    def child_paths(self,path=''):
        catalog=self.schema_catalog()
        if path not in catalog: raise KeyError(path)
        prefix=path+'.' if path else ''
        return tuple(p for p in catalog if p.startswith(prefix) and p!=path and '.' not in p[len(prefix):])

    def error_paths(self,data):
        return tuple(self.errors_for(data))

    def error_count(self,data):
        return sum(len(messages) for messages in self.errors_for(data).values())

    def first_error(self,data,default=None):
        errors=self.errors_for(data)
        return next((messages[0] for messages in errors.values() if messages),default)
