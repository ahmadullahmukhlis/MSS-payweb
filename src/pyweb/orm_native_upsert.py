"""Explicit single-statement bulk upserts, without implicit commits or ORM events."""
from dataclasses import dataclass
from itertools import islice
from sqlalchemy import UniqueConstraint, inspect
from sqlalchemy.sql.schema import Table

from .database import Model, SoftDeletes


@dataclass(frozen=True)
class UpsertResult:
    submitted: int
    affected: int
    identities: tuple


def _fields(names, available, *, nonempty=True):
    if not isinstance(names, (list, tuple)) or len(names) > 100:
        raise ValueError("Invalid upsert field selection")
    if (nonempty and not names or any(not isinstance(n, str) or n not in available for n in names)
            or len(set(names)) != len(names)):
        raise ValueError("Invalid upsert fields")
    return tuple(names)


def _mapping(model):
    if not isinstance(model, type) or not issubclass(model, Model):
        raise TypeError("Expected mapped model")
    mapper = inspect(model)
    if (not isinstance(mapper.local_table, Table) or mapper.inherits is not None
            or issubclass(model, SoftDeletes) or getattr(model, "__query_scopes__", ())):
        raise ValueError("Upsert requires an unscoped single-table model")
    table = mapper.local_table
    fields = {p.key: p.columns[0] for p in mapper.column_attrs
              if len(p.columns) == 1 and p.columns[0].table is table}
    return mapper, table, fields


def upsert_rows(session, model, rows, *, conflict, allowed, update=(),
                max_rows=100, max_bindings=900, actor=None, authorize=None):
    """Use a database-native conflict target; caller owns transaction and permissions.

    Empty update fields mean ON CONFLICT DO NOTHING. Returned identities are not
    ordered and do not distinguish inserts from updates. No model events are fired.
    """
    if (type(max_rows) is not int or not 1 <= max_rows <= 1000
            or type(max_bindings) is not int or not 1 <= max_bindings <= 900):
        raise ValueError("Invalid upsert budget")
    if (actor is not None or authorize is not None) and (actor is None or not callable(authorize)):
        raise PermissionError("Upsert denied")
    mapper, table, fields = _mapping(model)
    primary = {mapper.get_property_by_column(c).key for c in mapper.primary_key}
    allowed = _fields(allowed, fields)
    conflict = _fields(conflict, fields)
    update = _fields(update, fields, nonempty=False)
    if not set(conflict + update) <= set(allowed) or set(update) & (set(conflict) | primary):
        raise ValueError("Invalid conflict or update fields")
    if any(fields[n].computed is not None or fields[n].identity is not None for n in allowed):
        raise ValueError("Generated columns are not assignable")
    keys = {fields[n].key for n in conflict}
    constraints = [{c.key for c in table.primary_key.columns}]
    constraints.extend({c.key for c in constraint.columns}
                       for constraint in table.constraints
                       if isinstance(constraint, UniqueConstraint))
    if keys not in constraints:
        raise ValueError("Conflict fields require a declared unique constraint")
    if not session.in_transaction():
        raise RuntimeError("Active transaction required")
    if session.new or session.dirty or session.deleted:
        raise RuntimeError("Clean session required")
    dialect = session.get_bind(mapper=mapper).dialect.name
    if dialect == "sqlite":
        from sqlalchemy.dialects.sqlite import insert
    elif dialect == "postgresql":
        from sqlalchemy.dialects.postgresql import insert
    else:
        raise ValueError("Unsupported upsert dialect")
    prepared = []
    policy_rows = []
    seen = set()
    shape = None
    for row in islice(rows, max_rows + 1):
        if len(prepared) >= max_rows:
            raise ValueError("Upsert row budget exceeded")
        if (not isinstance(row, dict) or not set(conflict + update) <= row.keys()
                or not row.keys() <= set(allowed)):
            raise ValueError("Invalid upsert row")
        if shape is None:
            shape = set(row)
        elif shape != set(row):
            raise ValueError("Upsert rows must have identical fields")
        if (len(prepared) + 1) * len(shape) > max_bindings:
            raise ValueError("Upsert binding budget exceeded")
        identity = tuple(row[n] for n in conflict)
        if any(v is None for v in identity):
            raise ValueError("Null conflict key")
        try:
            if identity in seen:
                raise ValueError("Duplicate input conflict key")
            seen.add(identity)
        except TypeError:
            raise ValueError("Unhashable conflict key") from None
        if authorize is not None:
            from copy import deepcopy
            row=deepcopy(row)
            policy_rows.append(deepcopy(row))
        prepared.append({fields[k].key: v for k, v in row.items()})
    if not prepared:
        return UpsertResult(0, 0, ())
    if authorize is not None:
        from .orm_tools import sync_call
        for row in policy_rows:
            if sync_call(authorize,actor,row) is not True:raise PermissionError("Upsert denied")
        if not session.in_transaction() or session.new or session.dirty or session.deleted:
            raise RuntimeError("Clean active transaction required after authorization")
    statement = insert(table).values(prepared)
    target = [fields[n] for n in conflict]
    if update:
        statement = statement.on_conflict_do_update(
            index_elements=target,
            set_={fields[n]: statement.excluded[fields[n].key] for n in update},
        )
    else:
        statement = statement.on_conflict_do_nothing(index_elements=target)
    statement = statement.returning(*mapper.primary_key)
    result = session.execute(statement, bind_arguments={"mapper": mapper})
    try:
        identities = tuple(tuple(row) for row in result)
    finally:
        result.close()
    session.expire_all()
    return UpsertResult(len(prepared), len(identities), identities)


async def upsert_rows_async(session,model,rows,**options):
    """Execute the native upsert using the caller-owned async transaction.

    The existing synchronous authorization contract is preserved; callbacks
    must not return awaitables. No implicit commits or ORM events are added.
    """
    from sqlalchemy.ext.asyncio import AsyncSession
    if not isinstance(session,AsyncSession):raise TypeError("Expected AsyncSession")
    if not session.in_transaction():raise RuntimeError("Active transaction required")
    return await session.run_sync(lambda sync:upsert_rows(sync,model,rows,**options))
