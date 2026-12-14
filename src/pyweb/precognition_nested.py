"""Selected top-level nested groups using the existing preview HTTP protocol."""
from .precognition import LiveForm, NAME
from .nested_validation import Object, NestedValidator
from .validation import ValidationError

class NestedLiveForm(LiveForm):
    def __init__(self, schema, *, max_nodes=5000, max_errors=100):
        if not isinstance(schema, Object) or not 1 <= len(schema.fields) <= 100:
            raise ValueError("Expected bounded root object")
        self.schema = dict(schema.fields)
        if any(not isinstance(key,str) or not NAME.fullmatch(key) for key in self.schema):
            raise ValueError("Invalid nested form field")
        self.validator = NestedValidator(schema,max_nodes=max_nodes,max_errors=max_errors)
        self.max_nodes, self.max_errors = max_nodes,max_errors

    def preview(self, data, fields):
        if not isinstance(data,dict) or set(data)-self.schema.keys():
            raise ValidationError({"_payload":["Unexpected form data."]})
        if not fields or len(fields)>len(self.schema) or len(set(fields))!=len(fields) or any(key not in self.schema for key in fields):
            raise ValueError("Invalid preview field selection")
        selected = {key:self.schema[key] for key in fields}
        validator = NestedValidator(Object(selected),max_nodes=self.max_nodes,max_errors=self.max_errors)
        validator.validate({key:data[key] for key in fields if key in data})
