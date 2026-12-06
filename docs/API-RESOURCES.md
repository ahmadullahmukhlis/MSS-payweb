# API resources

Use a dedicated public Pydantic schema, not the ORM model itself:

```python
from pydantic import BaseModel
from pyweb.resources import Resource

class ProductFields(BaseModel):
    id: int
    name: str

class ProductResource(Resource):
    schema = ProductFields

# In an authorized route with an active database session:
return ProductResource.paginated(Product.query(session).order_by('id'), page=1)
```

`one`, `collection`, `paginated` and `from_page` return JSON-ready dictionaries. Pagination uses the existing ORM facade. Apply authorization and tenant constraints before creating resources. Explicit schemas must contain only intended public fields; custom serializers and nested schemas must be reviewed as application code. Resource projection is not authorization. Use a stable sort for paginated queries. Offset pagination is not a snapshot under concurrent updates.
