"""Selected concrete array and object paths for Precognition form previews."""
from copy import copy
import re

from .http_json_body_strict import validate_decoded_json
from .nested_validation import MISSING
from .precognition_nested import NestedLiveForm
from .validation import ValidationError

_INDEX = re.compile(r"0|[1-9][0-9]{0,2}")


class IndexedPathLiveForm(NestedLiveForm):
    """Validate selected concrete paths such as items.2.quantity.

    Unselected siblings' values are not validated. Array cardinality and
    ancestor shape still apply. Full final submission uses validate().
    """

    def _resolve_path(self, path):
        if not isinstance(path, str) or not 1 <= len(path) <= 1024:
            raise ValueError("Invalid preview path")
        parts = path.split(".")
        if len(parts) > 13:
            raise ValueError("Invalid preview depth")
        node = self.validator.schema
        for part in parts:
            kind, _, _, config = node
            if kind == "object" and part in config[0]:
                node = config[0][part]
            elif kind == "array" and _INDEX.fullmatch(part) and int(part) < config[2]:
                node = config[0]
            else:
                raise ValueError("Unknown preview path")
        return node

    def valid_selection(self, fields):
        if not isinstance(fields, (tuple, list)) or not 1 <= len(fields) <= 100:
            return False
        try:
            for path in fields:
                self._resolve_path(path)
            selected = set(fields)
            return len(selected) == len(fields) and not any(
                ".".join(path.split(".")[:i]) in selected
                for path in fields for i in range(1, len(path.split("."))))
        except (ValueError, TypeError):
            return False

    def _locate(self, data, path):
        node, value, prefix = self.validator.schema, data, []
        for part in path.split("."):
            kind, required, nullable, config = node
            name = ".".join(prefix) or "_payload"
            if value is MISSING:
                if required:
                    raise ValidationError({name: ["Field is required."]})
                return None, MISSING
            if value is None:
                if nullable:
                    return None, MISSING
                raise ValidationError({name: ["Field cannot be null."]})
            if kind == "object":
                if not isinstance(value, dict):
                    raise ValidationError({name: ["Must be an object."]})
                if config[1] and not value.keys() <= config[0].keys():
                    raise ValidationError({name: ["Unknown fields are not allowed."]})
                node = config[0][part]
                value = value.get(part, MISSING)
            else:
                if not isinstance(value, list):
                    raise ValidationError({name: ["Must be an array."]})
                if not config[1] <= len(value) <= config[2]:
                    raise ValidationError({name: ["Invalid array length."]})
                index = int(part)
                if index >= len(value):
                    raise ValidationError({path: ["Array item is missing."]})
                node = config[0]
                value = value[index]
            prefix.append(part)
        return node, value

    def preview(self, data, fields):
        if not self.valid_selection(fields):
            raise ValueError("Invalid preview field selection")
        try:
            validate_decoded_json(data, max_nodes=self.max_nodes, max_depth=64)
        except (ValueError, UnicodeError):
            raise ValidationError({"_payload": ["Validation complexity limit exceeded."]}) from None
        errors = {}
        for path in fields:
            if len(errors) >= self.max_errors:
                break
            try:
                node, value = self._locate(data, path)
                if node is None:
                    continue
                validator = copy(self.validator)
                validator.schema = ("object", True, False, ({"value": node}, True))
                validator.max_errors = self.max_errors - len(errors)
                validator.messages = {}
                validator.validate({} if value is MISSING else {"value": value})
            except ValidationError as exc:
                for key, messages in exc.errors.items():
                    target = path + key[5:] if key == "value" or key.startswith("value.") else key
                    if len(errors) < self.max_errors:
                        errors.setdefault(target, messages)
        if errors:
            raise ValidationError(errors)
