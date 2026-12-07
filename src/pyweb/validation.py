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
        choices = frozenset(param.split(','))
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


class Validator:
    def __init__(self, schema, *, reject_unknown=False):
        self.fields = {}
        self.reject_unknown = reject_unknown
        for field, specs in schema.items():
            specs = specs.split('|') if isinstance(specs, str) else tuple(specs)
            required = 'required' in specs
            nullable = 'nullable' in specs
            self.fields[field] = (required, nullable, 'sometimes' in specs, tuple(_compile(s) for s in specs if s not in ('required', 'nullable', 'sometimes')))

    def validate(self, data):
        if not isinstance(data, Mapping):
            raise ValidationError({'_payload': ['Must be an object.']})
        errors, result = {}, {}
        if self.reject_unknown and any(key not in self.fields for key in data):
            errors['_payload'] = ['Unknown fields are not allowed.']
        for field, (required, nullable, sometimes, rules) in self.fields.items():
            if field not in data:
                if required and not sometimes:
                    errors[field] = ['Field is required.']
                continue
            value = data[field]
            if required and (value is None or (isinstance(value, str) and not value.strip()) or (isinstance(value, (list, dict)) and not value)):
                errors[field] = ['Field is required.']
                continue
            if value is None and nullable:
                result[field] = None
                continue
            for rule in rules:
                if not rule.check(value, data):
                    errors.setdefault(field, []).append(rule.message)
                    break
            if field not in errors:
                result[field] = value
        if errors:
            raise ValidationError(errors)
        return result

    def validate_http(self, data):
        try:
            return self.validate(data)
        except ValidationError as exc:
            raise HTTPException(422, detail={'message': str(exc), 'errors': exc.errors}) from None
