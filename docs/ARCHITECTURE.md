# Architecture

The package uses FastAPI/Starlette ASGI for routing, typed request validation, OpenAPI and middleware; SQLAlchemy for database sessions and declarative models; Alembic Operations for versioned migrations; Jinja2 for server rendering. PyWeb provides the project layout, public facade, command line, generators and service components. It is not a PHP port or an independent low-level HTTP engine.

```
Browser / Mobile / Service -> ASGI Application -> Router / Middleware / Dependencies
                                               -> Controllers / Services / Policies
                                               -> Model / Transaction -> SQL database
                                               -> Queue / Events / Scheduler
```

## Route example

```python
from pyweb import Router
from pydantic import BaseModel
router = Router()
class ProductInput(BaseModel):
    name: str
    price_minor: int
@router.post('/products', status_code=201)
def create(data: ProductInput):
    return data.model_dump()
```

Use typed `fastapi.Request` for HTTP request injection. Async handlers work, but the SQLAlchemy facade uses synchronous sessions; use sync handlers for blocking database operations, or use a separately configured async SQLAlchemy engine. Route groups use `router.group('/prefix', other_router)` or FastAPI include_router. Middleware uses standard ASGI/FastAPI mechanisms.

## ORM

```python
from pyweb import Model
from sqlalchemy.orm import Mapped, mapped_column
class Product(Model):
    __tablename__ = 'products'
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
# Within a service:
with db.transaction() as session:
    Product.create(session, name='Example')
    products = Product.query(session).where('name','Example').get()
```

Write schema migrations using `op.create_table` etc. The facade provides query, where, filter, order_by, paginate, create and find; SQLAlchemy relationships and expressions are available directly. Transactions commit on successful context exit and roll back on errors. Migration commands must be run by a single deployment process; migration concurrency locking is not implemented. DDL transactional behavior varies by database.

## Dependency container

Bind services with `container.bind(Service, lambda c: Service(), singleton=True)`; resolve with `container.resolve(Service)`. Implement ServiceProvider.register and boot; supply providers to Application. FastAPI Depends handles request-scoped injection. Container is deliberately explicit, not yet automatic reflection-based injection.

## Services

`Cache` is in-memory TTL cache; `RedisCache` optional JSON Redis adapter. `Events` dispatches synchronous listeners. `Gate` defines and evaluates authorization callbacks (deny by default). `Storage` provides local binary file access; `S3Storage` optional boto3 adapter. `Mailer` sends SMTP text email. `Views` uses autoescaping. `Scheduler` supports in-process interval callbacks. `Queue` stores JSON jobs in SQL and claims by conditional update; retry on handler failure, failed state after configured attempts. Crash recovery, leases, distributed scheduling, retries administration, rate-limit distribution and exactly-once semantics are not provided. Never use this worker for irreversible payments without an idempotency and recovery design.
