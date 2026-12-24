"""Explicit JSON collection fields for generated CRUD forms.

JSON-backed collections are saved atomically with their parent resource.
They are not implicit many-to-many relationship or child-table mutations.
"""
from dataclasses import dataclass
from fastapi import HTTPException
from sqlalchemy import inspect, JSON
from pydantic import BaseModel
from .resource_relationships import RelationshipField


def invalid(key, message):
    raise HTTPException(422, detail=[{"loc": ["body", key], "msg": message, "type": "value_error"}])


def check_column(parent, key):
    if not isinstance(inspect(parent).column_attrs[key].columns[0].type, JSON):
        raise ValueError("Collection field requires an explicit JSON column")


@dataclass(frozen=True)
class MultiSelectField(RelationshipField):
    max_items: int = 50

    def check(self, parent, key):
        check_column(parent, key)
        target = inspect(self.model)
        if len(target.primary_key) != 1 or target.primary_key[0].key != "id" or target.primary_key[0].type.python_type is not int:
            raise ValueError("Related model requires integer id")
        if self.label not in target.column_attrs or target.column_attrs[self.label].columns[0].type.python_type is not str or not callable(self.scope):
            raise ValueError("Explicit label and scope required")
        if not 1 <= self.max_items <= 100:
            raise ValueError("Invalid collection limit")

    def identities(self, key, values):
        if not isinstance(values, list) or len(values) > self.max_items:
            invalid(key, "Invalid selection count")
        ids = []
        for value in values:
            try:
                if isinstance(value, bool):
                    raise ValueError()
                identity = int(value)
                if str(identity) != str(value) or not 0 < identity < 2**63:
                    raise ValueError()
            except (ValueError, TypeError, OverflowError):
                invalid(key, "Invalid selected record")
            ids.append(identity)
        if len(set(ids)) != len(ids):
            invalid(key, "Duplicate selected record")
        return ids

    def validate(self, key, value, session, user, request):
        ids = self.identities(key, value)
        for identity in ids:
            if self.query(session, user, request).where_key(identity).first() is None:
                invalid(key, "Selected record is unavailable")
        return ids

    def lookup_many(self, session, user, request, *, search="", page=1, size=25, selected_ids=None):
        ids = self.identities("selected_ids", selected_ids or [])
        result = self.lookup(session, user, request, search=search, page=page, size=size)
        chosen = []
        for identity in ids:
            row = self.query(session, user, request).where_key(identity).first()
            if row is not None:
                chosen.append({"value": str(row.id), "label": str(getattr(row, self.label))})
        result["selected_items"] = chosen
        return result

    def metadata(self):
        return {"type": "server-multi-select", "maxItems": self.max_items}


@dataclass(frozen=True)
class RepeaterField:
    schema: type[BaseModel]
    fields: tuple
    min_rows: int = 0
    max_rows: int = 50

    def check(self, parent, key):
        check_column(parent, key)
        if not isinstance(self.schema, type) or not issubclass(self.schema, BaseModel):
            raise ValueError("Repeater requires a Pydantic row schema")
        if not 0 <= self.min_rows <= self.max_rows <= 100 or not self.fields or len(self.fields) > 32:
            raise ValueError("Invalid repeater bounds")
        names = [f["name"] for f in self.fields]
        if len(names) != len(set(names)) or set(names) != set(self.schema.model_fields):
            raise ValueError("Repeater requires explicit row field definitions")
        for field in self.fields:
            if not isinstance(field, dict) or not set(field) <= {"name","label","type","required","defaultValue","min","max","minLength","maxLength","options"}:
                raise ValueError("Invalid repeater UI field")

    def validate(self, key, value, session, user, request):
        if not isinstance(value, list) or not self.min_rows <= len(value) <= self.max_rows:
            invalid(key, "Invalid number of records")
        from pydantic import ValidationError
        result = []
        for index, row in enumerate(value):
            if not isinstance(row, dict) or not set(row) <= set(self.schema.model_fields):
                invalid(key, "Invalid record at row " + str(index + 1))
            try:
                result.append(self.schema.model_validate(row).model_dump(mode="json"))
            except ValidationError as error:
                raise HTTPException(422, detail=[{"loc": ["body", key, index, *item["loc"]], "msg": item["msg"], "type": item["type"]} for item in error.errors(include_input=False, include_context=False, include_url=False)]) from None
        return result

    def metadata(self):
        return {"type": "repeater", "fields": list(self.fields), "minRows": self.min_rows, "maxRows": self.max_rows}
