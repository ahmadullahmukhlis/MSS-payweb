"""Laravel-inspired declarative validation for flat request payloads."""
from collections.abc import Mapping
from dataclasses import dataclass
import math
import re
from fastapi import HTTPException


@dataclass(frozen=True)
class Rule:
    check: object
    message: str


def _measure(value):
    if isinstance(value, (str, list, dict)):
        return len(value)
    if type(value) is int or (type(value) is float and math.isfinite(value)):
        return value
    return None


def _compile(spec):
    if isinstance(spec, Rule):
        if not callable(spec.check):
            raise TypeError('Rule check must be callable')
        if not isinstance(spec.message,str) or not spec.message.strip() or len(spec.message)>4096:
            raise ValueError("Invalid rule message")
        return spec
    if not isinstance(spec, str):
        raise TypeError('Expected rule name or Rule')
    name, sep, param = spec.partition(':')
    types = {'string': str, 'integer': int, 'boolean': bool, 'array': list, 'object': dict}
    if not sep and name in types:
        return Rule(lambda v, _: type(v) is types[name], f'Must be {name}.')
    if spec == 'numeric':
        return Rule(lambda v, _: type(v) is int or (type(v) is float and math.isfinite(v)), 'Must be numeric.')
    if spec == 'email':
        return Rule(lambda v, _: isinstance(v, str) and len(v) <= 254 and re.fullmatch(r'[^\s@]+@[^\s@.]+(?:\.[^\s@.]+)+', v) is not None, 'Must be an email address.')
    if sep and name in ('min', 'max'):
        bound = int(param)
        def check(value, _):
            size = _measure(value)
            return size is not None and (size >= bound if name == 'min' else size <= bound)
        return Rule(check, f'Must satisfy {name}:{bound}.')
    if sep and name == 'in' and param:
        values=param.split(',')
        if not all(values) or len(set(values))!=len(values):raise ValueError("Invalid enumeration options")
        choices = frozenset(values)
        return Rule(lambda v, _: isinstance(v, str) and v in choices, 'Invalid selection.')
    if sep and name == 'same' and param:
        return Rule(lambda v, data: param in data and type(v) is type(data[param]) and v == data[param], 'Values must match.')
    from .validation_catalog import compile_extra
    extra=compile_extra(spec)
    if extra is not None:return extra
    raise ValueError(f'Unknown or invalid validation rule: {spec}')


class ValidationError(ValueError):
    def __init__(self, errors):
        super().__init__('Request validation failed')
        self.errors = errors


def _empty(value):
    return (value is None or (isinstance(value, str) and not value.strip())
            or (isinstance(value, (list, dict)) and not value))


def _presence_rules(specs):
    conditions = []
    ordinary = []
    for spec in specs:
        if isinstance(spec, str) and spec.startswith('required_if:'):
            parts = spec[len('required_if:'):].split(',')
            if len(parts) < 2 or not parts[0] or not all(parts[1:]) or len(set(parts[1:]))!=len(parts[1:]):
                raise ValueError('Invalid required_if rule')
            field, choices = parts[0], frozenset(parts[1:])
            conditions.append(lambda data, field=field, choices=choices:
                              isinstance(data.get(field), str) and data[field] in choices)
        elif isinstance(spec,str) and spec.startswith("required_unless:"):
            parts=spec[len("required_unless:"):].split(",")
            if len(parts)<2 or not parts[0] or not all(parts[1:]) or len(set(parts[1:]))!=len(parts[1:]):raise ValueError("Invalid required_unless rule")
            field,choices=parts[0],frozenset(parts[1:])
            conditions.append(lambda data,field=field,choices=choices:
                              not (isinstance(data.get(field),str) and data[field] in choices))
        elif isinstance(spec,str) and spec.startswith("required_without_all:"):
            fields=tuple(spec[len("required_without_all:"):].split(","))
            if not all(fields) or len(set(fields))!=len(fields):
                raise ValueError("Invalid required_without_all rule")
            conditions.append(lambda data,fields=fields:all(_empty(data.get(field)) for field in fields))
        elif isinstance(spec, str) and spec.startswith('required_without:'):
            fields = tuple(spec[len('required_without:'):].split(','))
            if not all(fields) or len(set(fields))!=len(fields):
                raise ValueError('Invalid required_without rule')
            conditions.append(lambda data, fields=fields:
                              any(_empty(data.get(field)) for field in fields))
        elif isinstance(spec,str) and spec.partition(":")[0] in ("required_with","required_with_all"):
            name,sep,param=spec.partition(":")
            fields=tuple(param.split(","))
            if not sep or not all(fields) or len(set(fields))!=len(fields):
                raise ValueError("Invalid conditional presence rule")
            combine=all if name=="required_with_all" else any
            conditions.append(lambda data,fields=fields,combine=combine:
                              combine(not _empty(data.get(field)) for field in fields))
        else:
            ordinary.append(spec)
    return conditions, ordinary


class Validator:
    def __init__(self, schema, *, reject_unknown=False, stop_on_first=True):
        if type(stop_on_first) is not bool:raise ValueError('Invalid validation error mode')
        if type(reject_unknown) is not bool:raise ValueError("Invalid unknown-field policy")
        if not isinstance(schema,Mapping):raise TypeError("Expected validation schema mapping")
        if any(not isinstance(field,str) or not field or field=="_payload" for field in schema):
            raise ValueError("Invalid validation field name")
        if len(schema)>1000:raise ValueError('Too many validation fields')
        self.stop_on_first=stop_on_first
        self._custom_messages = {}
        self._field_labels = {}
        self.fields = {}
        self.reject_unknown = reject_unknown
        self.presence = {}
        self.bail_fields=set()
        self.missing_fields=set()
        self.conditional_missing = {}
        for field, specs in schema.items():
            from itertools import islice
            if isinstance(specs,str) and len(specs)>32768:raise ValueError('Rule text exceeds budget')
            if isinstance(specs,str):
                specs=specs.split('|',101)
            else:
                if isinstance(specs,(bytes,Mapping)):
                    raise TypeError("Expected rule string or iterable of rules")
                try:specs=tuple(islice(iter(specs),101))
                except TypeError:raise TypeError("Expected rule string or iterable of rules") from None
            if len(specs)>100:raise ValueError('Too many rules for field')
            flags=[s for s in specs if isinstance(s,str) and s in ("required","nullable","sometimes","present","bail","missing")]
            if len(set(flags))!=len(flags):raise ValueError("Duplicate presence rule")
            # Missing rules apply to key presence, including explicit nulls.
            missing_conditions = []
            remaining = []
            for spec in specs:
                name, sep, parameter = spec.partition(":") if isinstance(spec, str) else ("", "", "")
                if name not in ("missing_if", "missing_unless", "missing_with", "missing_with_all"):
                    remaining.append(spec)
                    continue
                parts = parameter.split(",")
                if not sep or not all(parts) or len(set(parts)) != len(parts):
                    raise ValueError("Invalid conditional missing rule")
                if name in ("missing_if", "missing_unless"):
                    if len(parts) < 2:
                        raise ValueError("Invalid conditional missing rule")
                    other, choices = parts[0], frozenset(parts[1:])
                    missing_conditions.append(lambda data, other=other, choices=choices, invert=name=="missing_unless":
                        (isinstance(data.get(other), str) and data[other] in choices) != invert)
                else:
                    combine = all if name == "missing_with_all" else any
                    missing_conditions.append(lambda data, parts=tuple(parts), combine=combine:
                        combine(key in data for key in parts))
            self.conditional_missing[field] = tuple(missing_conditions)
            conditions, ordinary = _presence_rules(remaining)
            if 'bail' in ordinary:self.bail_fields.add(field)
            if 'missing' in ordinary:
                if len(ordinary)!=1 or conditions or missing_conditions:raise ValueError("missing cannot be combined with other rules")
                self.missing_fields.add(field)
            required = 'required' in ordinary
            nullable = 'nullable' in ordinary
            present = 'present' in ordinary
            sometimes = 'sometimes' in ordinary
            if sometimes and (conditions or present):
                raise ValueError('sometimes conflicts with conditional presence rules')
            self.presence[field] = (present, conditions)
            self.fields[field] = (required, nullable, sometimes, tuple(_compile(s) for s in ordinary if s not in ('required', 'nullable', 'sometimes', 'present', 'bail', 'missing')))

    @staticmethod
    def _condition_matches(condition,data):
        from inspect import isawaitable,iscoroutine,isgenerator
        outcome=condition(data)
        if isgenerator(outcome):outcome.close()
        if isawaitable(outcome):
            if iscoroutine(outcome):outcome.close()
            raise TypeError("Validation callbacks must be synchronous")
        if type(outcome) is not bool:raise TypeError("Validation callbacks must return bool")
        return outcome

    def validate(self, data):
        if not isinstance(data, Mapping):
            raise ValidationError(self._format_errors({'_payload': ['Must be an object.']}))
        errors, result = {}, {}
        if self.reject_unknown and any(key not in self.fields for key in data):
            errors['_payload'] = ['Unknown fields are not allowed.']
        for field, (required, nullable, sometimes, rules) in self.fields.items():
            if field in self.missing_fields or any(self._condition_matches(condition,data) for condition in self.conditional_missing[field]):
                if field in data:errors[field]=["Field must be missing."]
                continue
            present, conditions = self.presence[field]
            required = required or any(self._condition_matches(condition,data) for condition in conditions)
            if field not in data:
                if required and not sometimes:
                    errors[field] = ['Field is required.']
                elif present:
                    errors[field] = ['Field must be present.']
                continue
            value = data[field]
            if required and _empty(value):
                errors[field] = ['Field is required.']
                continue
            if value is None and nullable:
                result[field] = None
                continue
            for rule in rules:
                outcome=rule.check(value,data)
                from inspect import isawaitable,iscoroutine,isgenerator
                if isgenerator(outcome):outcome.close()
                if isawaitable(outcome):
                    if iscoroutine(outcome):outcome.close()
                    raise TypeError("Validation callbacks must be synchronous")
                if type(outcome) is not bool:raise TypeError("Validation callbacks must return bool")
                if not outcome:
                    errors.setdefault(field, []).append(rule.message)
                    if self.stop_on_first or field in self.bail_fields:break
            if field not in errors:
                result[field] = value
        if errors:
            raise ValidationError(self._format_errors(errors))
        return result

    def with_messages(self, messages):
        """Return a validator variant with field-specific or wildcard messages.

        Keys are (field, original_message) pairs; "*" selects any field.
        """
        from copy import copy
        if not isinstance(messages, Mapping) or len(messages) > 1000:
            raise ValueError("Invalid custom messages")
        for key, value in messages.items():
            if (not isinstance(key, tuple) or len(key) != 2 or
                    any(not isinstance(part, str) or not part for part in key) or
                    (key[0] not in self.fields and key[0] not in ("*", "_payload")) or
                    not isinstance(value, str) or not value or len(value) > 1000):
                raise ValueError("Invalid custom message")
        variant = copy(self)
        variant._custom_messages = {**self._custom_messages, **messages}
        return variant

    def with_attributes(self, labels):
        """Assign human-readable labels to the :attribute placeholder."""
        from copy import copy
        if not isinstance(labels, Mapping) or any(
                key not in self.fields or not isinstance(label, str) or
                not label.strip() or len(label) > 200 for key, label in labels.items()):
            raise ValueError("Invalid field labels")
        variant = copy(self)
        variant._field_labels = {**self._field_labels, **labels}
        return variant

    def _format_errors(self, errors):
        return {field: [
            self._custom_messages.get((field, message),
                self._custom_messages.get(("*", message), message))
                .replace(":attribute", self._field_labels.get(field, field))
            if (field, message) in self._custom_messages or ("*", message) in self._custom_messages
            else message
            for message in messages] for field, messages in errors.items()}

    def field_names(self):
        """Return declared input field names in schema order."""
        return tuple(self.fields)

    def required_fields(self):
        """Return unconditionally required fields (excluding sometimes rules)."""
        return tuple(field for field,(required,_,sometimes,_) in self.fields.items()
                     if required and not sometimes and field not in self.missing_fields
                     and not self.conditional_missing[field])

    def errors_for(self,data):
        """Return validation errors without retaining request data or error state."""
        try:self.validate(data)
        except ValidationError as exc:
            return {field:list(messages) for field,messages in exc.errors.items()}
        return {}

    def passes(self,data):
        """Return True when validation succeeds, without retaining request state."""
        try:self.validate(data)
        except ValidationError:return False
        return True

    def fails(self,data):
        return not self.passes(data)

    def optional_fields(self):
        required=set(self.required_fields())
        return tuple(field for field in self.fields
                     if field not in required and (not self.fields[field][0] or self.fields[field][2])
                     and not self.presence[field][0] and not self.presence[field][1]
                     and field not in self.missing_fields and not self.conditional_missing[field])

    def nullable_fields(self):
        return tuple(field for field,(_,nullable,_,_) in self.fields.items() if nullable)

    def conditional_fields(self):
        return tuple(field for field,(_,conditions) in self.presence.items() if conditions)

    def sometimes_fields(self):
        return tuple(field for field,(_,_,sometimes,_) in self.fields.items() if sometimes)

    def present_fields(self):
        return tuple(field for field,(present,_) in self.presence.items() if present)

    def conditionally_missing_fields(self):
        return tuple(field for field, conditions in self.conditional_missing.items() if conditions)

    def prohibited_fields(self):
        return tuple(field for field in self.fields if field in self.missing_fields)

    def unknown_fields(self,data):
        if not isinstance(data,Mapping): raise TypeError('Expected mapping')
        return tuple(key for key in data if key not in self.fields)

    def validate_only(self,data,*keys):
        if any(not isinstance(key,str) or key not in self.fields for key in keys): raise ValueError('Unknown projection field')
        result=self.validate(data)
        return {key:result[key] for key in keys if key in result}

    def validate_except(self,data,*keys):
        if any(not isinstance(key,str) or key not in self.fields for key in keys): raise ValueError('Unknown projection field')
        return {key:value for key,value in self.validate(data).items() if key not in keys}

    def validate_input(self,data):
        from .request_input import RequestInput
        return RequestInput(self.validate(data))


    def has_field(self,field):
        return isinstance(field,str) and field in self.fields

    def field_count(self):
        return len(self.fields)

    def rule_count(self,field):
        if not self.has_field(field):raise KeyError(field)
        return len(self.fields[field][3])

    def bail_enabled(self,field):
        if not self.has_field(field):raise KeyError(field)
        return self.stop_on_first or field in self.bail_fields

    def error_fields(self,data):
        return tuple(self.errors_for(data))

    def error_count(self,data):
        return sum(len(messages) for messages in self.errors_for(data).values())

    def first_error(self,data,default=None):
        return next((messages[0] for messages in self.errors_for(data).values() if messages),default)

    def field_errors(self,data,field):
        return tuple(self.errors_for(data).get(field,()))

    def validate_result(self,data):
        try: return {'valid':True,'data':self.validate(data),'errors':{}}
        except ValidationError as exc: return {'valid':False,'data':None,'errors':{k:list(v) for k,v in exc.errors.items()}}

    def validate_or_else(self,data,fallback):
        from .orm_tools import sync_call
        if not callable(fallback): raise TypeError('Expected fallback callback')
        try: return self.validate(data)
        except ValidationError as exc: return sync_call(fallback,{k:list(v) for k,v in exc.errors.items()})

    def validate_http(self, data):
        try:
            return self.validate(data)
        except ValidationError as exc:
            raise HTTPException(422, detail={'message': str(exc), 'errors': exc.errors}) from None

    def validate_batch(self, rows, *, maximum=100):
        from itertools import islice
        if type(maximum) is not int or not 1 <= maximum <= 1000 or isinstance(rows, (str, bytes, Mapping)):
            raise ValueError("Invalid batch")
        try: items = tuple(dict(row) if isinstance(row,Mapping) else row for row in islice(iter(rows),maximum+1))
        except TypeError: raise ValueError("Invalid batch") from None
        if len(items) > maximum:
            raise ValueError("Batch exceeds limit")
        return [self.validate(row) for row in items]

    def batch_report(self, rows, *, maximum=100, minimum=0):
        from itertools import islice
        if type(maximum) is not int or type(minimum) is not int or not 0 <= minimum <= maximum:
            raise ValueError("Invalid batch minimum")
        if type(maximum) is not int or not 1 <= maximum <= 1000 or isinstance(rows, (str, bytes, Mapping)):
            raise ValueError("Invalid batch")
        try: items = tuple(dict(row) if isinstance(row,Mapping) else row for row in islice(iter(rows),maximum+1))
        except TypeError: raise ValueError("Invalid batch") from None
        if len(items) > maximum:
            raise ValueError("Batch exceeds limit")
        if len(items) < minimum:
            raise ValueError("Batch below minimum size")
        valid, errors = {}, {}
        for index, row in enumerate(items):
            try:
                valid[index] = self.validate(row)
            except ValidationError as exc:
                errors[index] = exc.errors
        return {"valid": valid, "errors": errors}

    def named_batch_report(self,rows,*,maximum=100,aliases=None,defaults=None):
        """Validate named records and preserve their caller-selected identifiers."""
        if type(maximum) is not int or not 1<=maximum<=1000 or not isinstance(rows,Mapping) or len(rows)>maximum:
            raise ValueError("Invalid named batch")
        if aliases is not None:
            if not isinstance(aliases,Mapping) or any(not isinstance(k,str) or not k or not isinstance(v,str) or v not in self.fields for k,v in aliases.items()):
                raise ValueError("Invalid aliases")
            aliases=dict(aliases)
        if defaults is None:defaults={}
        if not isinstance(defaults,Mapping) or any(key not in self.fields for key in defaults):
            raise ValueError("Invalid validation defaults")
        defaults=dict(defaults)
        entries=tuple(rows.items())
        if any(not isinstance(key,str) or not key.strip() or len(key)>128 or
               any(ord(ch)<32 or ord(ch)==127 for ch in key) for key,_ in entries):
            raise ValueError("Invalid record identifier")
        if len({key for key,_ in entries})!=len(entries):raise ValueError("Duplicate record identifier")
        prepared=[(key,dict(row) if isinstance(row,Mapping) else row) for key,row in entries]
        valid,errors={},{}
        for key,row in prepared:
            try:
                if isinstance(row,Mapping):
                    normalized={}
                    for field,value in row.items():
                        target=aliases.get(field,field) if aliases is not None else field
                        if target in normalized:
                            raise ValidationError(self._format_errors({"_payload":["Ambiguous field aliases."]}))
                        normalized[target]=value
                    row={**defaults,**normalized}
                valid[key]=self.validate(row)
            except ValidationError as exc:errors[key]=exc.errors
        return {"valid":valid,"errors":errors}

    def validate_named_selection(self, rows, identifiers, *, maximum=100, aliases=None, defaults=None):
        """Require an exact named record selection and preserve requested order."""
        if type(maximum) is not int or not 1 <= maximum <= 1000:
            raise ValueError("Invalid named batch budget")
        if not isinstance(identifiers, (list, tuple)) or len(identifiers) > maximum:
            raise ValueError("Invalid record selection")
        identifiers = tuple(identifiers)
        if any(not isinstance(key, str) or not key.strip() or len(key) > 128
               or any(ord(ch) < 32 or ord(ch) == 127 for ch in key)
               for key in identifiers):
            raise ValueError("Invalid record identifier")
        if len(set(identifiers)) != len(identifiers):
            raise ValueError("Duplicate record identifier")
        if not isinstance(rows, Mapping) or len(rows) > maximum:
            raise ValueError("Invalid named batch")
        from .json_serialization import pointer_join
        rows = dict(rows)
        errors = {pointer_join(key): ["Field is required."] for key in identifiers if key not in rows}
        expected = set(identifiers)
        for key in rows:
            if not isinstance(key, str) or not key.strip() or len(key) > 128 or any(ord(ch) < 32 or ord(ch) == 127 for ch in key):
                raise ValueError("Invalid record identifier")
            if key not in expected:
                errors[pointer_join(key)] = ["Unexpected record."]
        if errors:
            raise ValidationError(errors)
        return self.validate_named_batch({key: rows[key] for key in identifiers},
                                         maximum=maximum, aliases=aliases, defaults=defaults)

    def validate_named_batch(self,rows,*,maximum=100,aliases=None,defaults=None):
        """Validate all named records, reporting failures with JSON Pointer paths."""
        from .json_serialization import pointer_join
        report=self.named_batch_report(rows,maximum=maximum,aliases=aliases,defaults=defaults)
        if report["errors"]:
            errors={}
            for key,fields in report["errors"].items():
                for field,messages in fields.items():
                    path=pointer_join(key) if field=="_payload" else pointer_join(key,field)
                    errors[path]=messages
            raise ValidationError(errors)
        return report["valid"]

    def validate_named_at(self,payload,key,*,maximum=100,aliases=None,defaults=None,identifiers=None,minimum=0):
        """Validate a nested named record mapping using JSON Pointer error paths."""
        from .json_serialization import pointer_join
        if not isinstance(key,str) or not key or len(key)>128 or any(ord(ch)<32 or ord(ch)==127 for ch in key):
            raise ValueError("Invalid object field name")
        if type(maximum) is not int or not 1<=maximum<=1000:
            raise ValueError("Invalid named batch budget")
        if type(minimum) is not int or not 0 <= minimum <= maximum:
            raise ValueError("Invalid named batch minimum")
        prefix=pointer_join(key)
        if not isinstance(payload,Mapping):
            raise ValidationError(self._format_errors({"_payload":["Must be an object."]}))
        if key not in payload:
            raise ValidationError({prefix:["Field is required."]})
        rows=payload[key]
        if not isinstance(rows,Mapping):
            raise ValidationError({prefix:["Must be an object."]})
        if len(rows)>maximum:
            raise ValidationError({prefix:["Object exceeds limit."]})
        if len(rows)<minimum:
            raise ValidationError({prefix:["Object below minimum size."]})
        try:
            if identifiers is not None:
                return self.validate_named_selection(rows,identifiers,maximum=maximum,
                                                     aliases=aliases,defaults=defaults)
            return self.validate_named_batch(rows,maximum=maximum,aliases=aliases,defaults=defaults)
        except ValidationError as exc:
            raise ValidationError({prefix+path:messages for path,messages in exc.errors.items()}) from exc

    def validate_at(self, payload, key):
        if not isinstance(key,str) or not key or "." in key:
            raise ValueError("Expected a single object field name")
        if not isinstance(payload, Mapping):
            raise ValidationError(self._format_errors({"_payload": ["Must be an object."]}))
        if key not in payload:
            raise ValidationError(self._format_errors({key: ["Field is required."]}))
        try:
            return self.validate(payload[key])
        except ValidationError as exc:
            raise ValidationError({f"{key}.{field}": messages for field, messages in exc.errors.items()}) from exc

    def validate_mapped_at(self, payload, key, aliases):
        """Validate a nested record with field aliases and prefixed errors."""
        if not isinstance(key, str) or not key or "." in key:
            raise ValueError("Expected a single object field name")
        if not isinstance(aliases, Mapping) or any(
                not isinstance(source, str) or not source or not isinstance(target, str)
                or target not in self.fields for source, target in aliases.items()):
            raise ValueError("Invalid aliases")
        if not isinstance(payload, Mapping):
            raise ValidationError(self._format_errors({"_payload": ["Must be an object."]}))
        if key not in payload:
            raise ValidationError(self._format_errors({key: ["Field is required."]}))
        if not isinstance(payload[key], Mapping):
            raise ValidationError({key: ["Must be an object."]})
        try:
            return self.validate_mapped(payload[key], aliases)
        except ValidationError as exc:
            raise ValidationError({key if field == "_payload" else f"{key}.{field}": messages
                                   for field, messages in exc.errors.items()}) from exc

    def validate_array_at(self, payload, key, *, maximum=100, minimum=0):
        """Validate nested object arrays and report errors at indexed field paths."""
        if type(maximum) is not int or not 1 <= maximum <= 1000:
            raise ValueError("Invalid array validation budget")
        if type(minimum) is not int or not 0 <= minimum <= maximum:
            raise ValueError("Invalid array minimum")
        if not isinstance(key, str) or not key or "." in key:
            raise ValueError("Expected a single array field name")
        if not isinstance(payload, Mapping):
            raise ValidationError(self._format_errors({"_payload": ["Must be an object."]}))
        if key not in payload:
            raise ValidationError(self._format_errors({key: ["Field is required."]}))
        rows = payload[key]
        if not isinstance(rows, list):
            raise ValidationError(self._format_errors({key: ["Must be array."]}))
        if len(rows) > maximum:
            raise ValidationError(self._format_errors({key: ["Array exceeds limit."]}))
        if len(rows) < minimum:
            raise ValidationError(self._format_errors({key: ["Array below minimum size."]}))
        report = self.batch_report(rows, maximum=maximum)
        if report["errors"]:
            raise ValidationError({
                f"{key}.{index}" + ("" if field == "_payload" else f".{field}"): messages
                for index, errors in report["errors"].items()
                for field, messages in errors.items()
            })
        return list(report["valid"].values())

    def validate_with_defaults(self, data, defaults):
        if not isinstance(data, Mapping) or not isinstance(defaults, Mapping) or any(k not in self.fields for k in defaults):
            raise ValueError("Invalid validation defaults")
        return self.validate({**defaults, **data})

    def validate_mapped(self, data, aliases):
        if not isinstance(data, Mapping) or not isinstance(aliases, Mapping) or any(not isinstance(k, str) or not k or not isinstance(v,str) or v not in self.fields for k, v in aliases.items()):
            raise ValueError("Invalid aliases")
        normalized = {}
        for key, value in data.items():
            target = aliases.get(key, key)
            if target in normalized:
                raise ValidationError(self._format_errors({"_payload": ["Ambiguous field aliases."]}))
            normalized[target] = value
        return self.validate(normalized)

    def rule_messages(self, field):
        if not self.has_field(field):
            raise KeyError(field)
        return tuple(rule.message for rule in self.fields[field][3])

    def required_for(self, data):
        if not isinstance(data, Mapping):
            raise TypeError("Expected mapping")
        return tuple(field for field, (required, _, sometimes, _) in self.fields.items()
                     if field not in self.missing_fields
                     and not any(self._condition_matches(check,data) for check in self.conditional_missing[field])
                     and not sometimes
                     and (required or any(self._condition_matches(check,data) for check in self.presence[field][1])))

    def missing_required(self, data):
        if not isinstance(data,Mapping):raise TypeError("Expected mapping")
        missing=[]
        for field,(required,_,sometimes,_) in self.fields.items():
            if field in self.missing_fields or any(self._condition_matches(check,data) for check in self.conditional_missing[field]):
                continue
            present,conditions=self.presence[field]
            required=required or any(self._condition_matches(check,data) for check in conditions)
            if field not in data:
                if (required and not sometimes) or present:missing.append(field)
            elif required and _empty(data[field]):
                missing.append(field)
        return tuple(missing)

    def validate_union(self, data, *alternatives):
        if len(alternatives) > 20 or any(not isinstance(v, Validator) for v in alternatives):
            raise ValueError("Invalid alternative validators")
        for validator in (self, *alternatives):
            try:
                return validator.validate(data)
            except ValidationError:
                continue
        raise ValidationError(self._format_errors({"_payload": ["No validation alternative matched."]}))

    def validate_then(self, data, callback):
        from .orm_tools import sync_call
        if not callable(callback):
            raise TypeError("Expected callback")
        return sync_call(callback, self.validate(data))


    def validate_discriminated(self, data, field, variants):
        """Validate a discriminator using this schema, then validate the full variant."""
        if not isinstance(field, str) or field not in self.fields:
            raise ValueError("Unknown discriminator field")
        if not isinstance(variants, Mapping) or not 1 <= len(variants) <= 100 or any(
                not isinstance(key, str) or not key or not isinstance(value, Validator)
                or field not in value.fields for key, value in variants.items()):
            raise ValueError("Invalid discriminator variants")
        variants=dict(variants)
        if not isinstance(data, Mapping):
            raise ValidationError(self._format_errors({"_payload": ["Must be an object."]}))
        # The discriminator schema may itself enforce other common fields.
        common = self.validate({key: value for key, value in data.items() if key in self.fields})
        tag = common.get(field)
        if not isinstance(tag, str) or tag not in variants:
            raise ValidationError(self._format_errors({field: ["Unknown discriminator."]}))
        result = variants[tag].validate(data)
        if result.get(field) != tag:
            raise ValidationError(self._format_errors({field: ["Discriminator must be retained."]}))
        return result



    def validate_exclusive_union(self, data, *alternatives):
        """Accept a payload only when exactly one schema validates it."""
        if not 1 <= len(alternatives) <= 20 or any(not isinstance(v, Validator) for v in alternatives):
            raise ValueError("Invalid alternative validators")
        matched = None
        found = False
        for validator in (self, *alternatives):
            try:
                result = validator.validate(data)
            except ValidationError:
                continue
            if found:
                raise ValidationError(self._format_errors({"_payload": ["Multiple validation alternatives matched."]}))
            matched = result
            found = True
        if not found:
            raise ValidationError(self._format_errors({"_payload": ["No validation alternative matched."]}))
        return matched



def cross_field_rule(fields,check,message):
    if not isinstance(fields,(tuple,list)) or not 1<=len(fields)<=100 or any(not isinstance(k,str) or not k for k in fields) or len(set(fields))!=len(fields) or not callable(check) or not isinstance(message,str) or not 1<=len(message)<=500:raise ValueError("Invalid cross-field rule")
    return {"fields":tuple(fields),"check":check,"message":message}

def cross_field_rules(rules):
    if not isinstance(rules,dict) or not 1<=len(rules)<=100:raise ValueError("Invalid rule inventory")
    prepared={}
    for name,spec in rules.items():
        if not isinstance(name,str) or not name or not isinstance(spec,dict) or set(spec)!={"fields","check","message"}:
            raise ValueError("Invalid cross-field rule inventory")
        prepared[name]=cross_field_rule(**spec)
    return prepared

def cross_field_errors(data,rules):
    from .orm_tools import sync_call
    if not isinstance(data,Mapping):raise TypeError("Expected mapping")
    errors={}
    for name,rule in cross_field_rules(rules).items():
        if not all(k in data for k in rule["fields"]):continue
        if sync_call(rule["check"],{k:data[k] for k in rule["fields"]}) is not True:errors.setdefault(rule["fields"][0],[]).append(rule["message"])
    return errors

def cross_field_validate(validator,data,rules):
    if not isinstance(validator,Validator):raise TypeError("Expected Validator")
    rules=cross_field_rules(rules)
    row=validator.validate(data)
    errors=cross_field_errors(row,rules)
    if errors:raise ValidationError(validator._format_errors(errors))
    return row

def cross_field_order(left,right,*,strict=False):
    if type(strict) is not bool:raise ValueError("Invalid ordering")
    def ordered(values):
        try:
            return (values[left]<values[right] if strict else values[left]<=values[right]) is True
        except (TypeError,ValueError,ArithmeticError):
            return False
    return cross_field_rule([left,right],ordered,"Invalid order")

def cross_field_distinct(fields):
    from itertools import combinations
    def distinct(values):
        return all(a!=b for a,b in combinations(values.values(),2))
    return cross_field_rule(fields,distinct,"Values must be distinct")

def cross_field_sum_limit(fields,maximum):
    def finite(value):
        return type(value) is int or (type(value) is float and math.isfinite(value))
    if not finite(maximum):raise ValueError("Invalid maximum")
    def within_limit(values):
        if not all(finite(value) for value in values.values()):return False
        try:
            total=sum(values.values())
            return finite(total) and total<=maximum
        except (OverflowError,ValueError):
            return False
    return cross_field_rule(fields,within_limit,"Combined value exceeds limit")

def cross_field_report(validator,data,rules):
    try:cross_field_validate(validator,data,rules)
    except ValidationError as exc:return {"valid":False,"errors":exc.errors}
    return {"valid":True,"errors":{}}

def cross_field_callback(validator,rules):
    if not isinstance(validator,Validator):raise TypeError("Expected Validator")
    rules=cross_field_rules(rules)
    return lambda data:cross_field_validate(validator,data,rules)

def cross_field_batch(validator,rows,rules,*,maximum=100):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=1000:raise ValueError("Invalid budget")
    if not isinstance(validator,Validator) or isinstance(rows,(str,bytes,Mapping)):
        raise ValueError("Invalid batch")
    rules=cross_field_rules(rules)
    try:rows=tuple(dict(row) if isinstance(row,Mapping) else row for row in islice(iter(rows),maximum+1))
    except TypeError:raise ValueError("Invalid batch") from None
    if len(rows)>maximum:raise ValueError("Batch too large")
    return tuple(cross_field_validate(validator,r,rules) for r in rows)

def cross_field_batch_report(validator, rows, rules, *, maximum=100):
    """Collect indexed field and cross-field errors without stopping at the first row."""
    from itertools import islice
    if not isinstance(validator,Validator) or type(maximum) is not int or not 1<=maximum<=1000 or isinstance(rows,(str,bytes,Mapping)):
        raise ValueError("Invalid batch")
    rules=cross_field_rules(rules)
    try:items=tuple(dict(row) if isinstance(row,Mapping) else row for row in islice(iter(rows),maximum+1))
    except TypeError:raise ValueError("Invalid batch") from None
    if len(items)>maximum:
        raise ValueError("Batch too large")
    valid,errors={},{}
    for index,row in enumerate(items):
        try:
            valid[index]=cross_field_validate(validator,row,rules)
        except ValidationError as exc:
            errors[index]=exc.errors
    return {"valid":valid,"errors":errors}

def cross_field_equal(fields):
    """Require identical JSON values across all supplied fields."""
    from .json_serialization import json_equal
    def check(values):
        items=tuple(values.values())
        return all(json_equal(items[0],item) for item in items[1:])
    return cross_field_rule(fields,check,"Values must match")
