"""Explicit, schema-driven JSON resources for HTTP APIs."""
from collections.abc import Mapping
from pydantic import BaseModel, RootModel


class Resource:
    """Subclass and declare a Pydantic schema with public response fields only."""
    schema: type[BaseModel]

    @classmethod
    def item(cls, value):
        schema = cls.schema
        if not isinstance(schema, type) or not issubclass(schema, BaseModel) or issubclass(schema, RootModel):
            raise TypeError('Resource schema must be a named-field Pydantic model')
        # Validate from attributes for ORM instances; never dump the input object.
        model = schema.model_validate(value, from_attributes=True)
        # Even if the validated value is a subclass, only declared fields may leave the API.
        return model.model_dump(mode='json', include=set(schema.model_fields), by_alias=True, serialize_as_any=False)

    @classmethod
    def one(cls, value):
        return {'data': cls.item(value)}

    @classmethod
    def collection(cls, values):
        return {'data': [cls.item(value) for value in values]}

    @classmethod
    def paginated(cls, query, *, page=1, per_page=20):
        result = query.page(page=page, per_page=per_page)
        return cls.from_page(result)

    @classmethod
    def from_page(cls, result: Mapping):
        fields = ('total', 'page', 'per_page', 'last_page')
        meta = {name: result[name] for name in fields}
        if any(type(value) is not int for value in meta.values()):
            raise ValueError('Pagination metadata must be integers')
        if meta['total'] < 0 or meta['page'] < 1 or not 1 <= meta['per_page'] <= 100:
            raise ValueError('Invalid pagination metadata')
        if meta['last_page'] != (meta['total'] + meta['per_page'] - 1) // meta['per_page']:
            raise ValueError('Invalid last page')
        data = [cls.item(value) for value in result['data']]
        if len(data) > meta['per_page'] or len(data) > max(0, meta['total'] - (meta['page'] - 1) * meta['per_page']):
            raise ValueError('Invalid page size')
        return {'data': data, 'meta': meta}
