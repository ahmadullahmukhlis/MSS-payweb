"""Explicit model lifecycle helpers; callers authorize all writes."""
from sqlalchemy import inspect
from sqlalchemy.orm import object_session
from .database import SoftDeletes
from .orm_tools import column


def _active(model, session):
    if object_session(model) is not session or not inspect(model).persistent or model in session.deleted:
        raise ValueError("Expected persistent model in current session")


def _allowed_fields(allowed):
    from itertools import islice
    from collections.abc import Mapping
    if isinstance(allowed,(str,bytes,Mapping)):raise ValueError("Invalid allowed fields")
    try:fields=tuple(islice(iter(allowed),101))
    except TypeError:raise ValueError("Invalid allowed fields") from None
    if len(fields)>100 or any(not isinstance(k,str) or not k for k in fields):raise ValueError("Invalid allowed fields")
    return frozenset(fields)


def _fields(model, values, allowed):
    if not isinstance(values, dict) or not set(values) <= _allowed_fields(allowed):
        raise ValueError("Invalid fields")
    for name in values:
        column(model, name)
    return values


def _validate_model_fill(model, values, allowed):
    _fields(model, values, allowed)
    mapper = inspect(model)
    protected = {mapper.get_property_by_column(c).key for c in mapper.primary_key} | {"deleted_at"}
    if protected.intersection(values):
        raise ValueError("Protected fields")


def _validate_fill(instance, values, allowed):
    _validate_model_fill(type(instance), values, allowed)


def fill(instance, values, *, allowed):
    _validate_fill(instance, values, allowed)
    for name, value in values.items():
        setattr(instance, name, value)
    return instance


def is_dirty(instance, *names):
    state = inspect(instance)
    names = names or tuple(a.key for a in state.mapper.column_attrs)
    for name in names:
        column(type(instance), name)
    return any(state.attrs[name].history.has_changes() for name in names)


def is_clean(instance, *names):
    return not is_dirty(instance, *names)


def dirty_values(instance):
    state = inspect(instance)
    return {a.key: getattr(instance, a.key) for a in state.mapper.column_attrs
            if state.attrs[a.key].history.has_changes()}


def original_values(instance):
    state = inspect(instance)
    result = {}
    for attr in state.mapper.column_attrs:
        history = state.attrs[attr.key].history
        if history.deleted:
            result[attr.key] = history.deleted[0]
        elif not history.has_changes() and history.unchanged:
            result[attr.key] = history.unchanged[0]
    return result


def refresh(instance, session):
    _active(instance, session)
    session.refresh(instance)
    return instance


def fresh(instance, session):
    _active(instance, session)
    # SQLAlchemy identity maps return the same instance, not a detached copy.
    identity = inspect(instance).identity
    with session.no_autoflush:
        query = type(instance).query(session).filter(*[
            key == value for key, value in zip(inspect(type(instance)).primary_key, identity, strict=True)
        ])
        return query._new(query.statement.execution_options(populate_existing=True)).first()


def replicate(instance, *, allowed, overrides=None):
    mapper = inspect(type(instance))
    protected = {mapper.get_property_by_column(c).key for c in mapper.primary_key} | {"deleted_at", "created_at", "updated_at"}
    from copy import deepcopy
    from itertools import islice
    from collections.abc import Mapping
    if isinstance(allowed,(str,bytes,Mapping)):raise ValueError("Invalid replication fields")
    try:names=tuple(islice(iter(allowed),101))
    except TypeError:raise ValueError("Invalid replication fields") from None
    if len(names)>100 or any(not isinstance(name,str) or not name for name in names) or len(set(names))!=len(names):raise ValueError("Invalid replication fields")
    if protected.intersection(names):
        raise ValueError("Cannot copy identity or lifecycle fields")
    for name in names:
        column(type(instance), name)
    overrides = _fields(type(instance), {} if overrides is None else overrides, names)
    from sqlalchemy.orm.attributes import NO_VALUE
    state=inspect(instance)
    values={}
    for name in names:
        value=overrides[name] if name in overrides else state.attrs[name].loaded_value
        if value is NO_VALUE:raise ValueError("Replication field is not loaded")
        values[name]=value
    return type(instance)(**deepcopy(values))


def _lookup(model, session, match, allowed):
    _fields(model, match, allowed)
    if not match:
        raise ValueError("Expected nonempty lookup")
    return model.query(session).filter(*(column(model, name) == value for name, value in match.items()))


def first_or_new(model, session, match, defaults=None, *, allowed):
    allowed=_allowed_fields(allowed)
    _fields(model,match,allowed)
    defaults = {} if defaults is None else defaults
    _validate_model_fill(model,defaults,allowed)
    if "deleted_at" in match:raise ValueError("Protected fields")
    if set(match) & set(defaults):
        raise ValueError("Defaults cannot override lookup")
    query = _lookup(model, session, match, allowed)
    found = query.first()
    return found if found is not None else model(**match, **defaults)


def first_or_create(model, session, match, defaults=None, *, allowed):
    instance = first_or_new(model, session, match, defaults, allowed=allowed)
    if inspect(instance).transient:
        session.add(instance)
        session.flush()
    return instance


def create_or_first(model, session, match, defaults=None, *, allowed):
    """Attempt an insert, then recover a matching row after a unique conflict.

    Requires a declared non-null unique key, a clean caller-owned transaction,
    and an unscoped model. Recovery uses the transaction's existing isolation
    level; if the winning row is not visible, the original error is raised.
    """
    import sqlite3
    from sqlalchemy import UniqueConstraint
    from sqlalchemy.exc import IntegrityError
    from .orm_tools import savepoint
    allowed = _allowed_fields(allowed)
    _fields(model, match, allowed)
    defaults = _fields(model, {} if defaults is None else defaults, allowed)
    mapper = inspect(model)
    if (not match or set(match) & set(defaults) or any(v is None for v in match.values())
            or mapper.inherits is not None or mapper.persist_selectable is not mapper.local_table
            or issubclass(model, SoftDeletes) or getattr(model, "__query_scopes__", ())):
        raise ValueError("Expected an unscoped model and non-null unique lookup")
    table = mapper.local_table
    columns = {p.key: p.columns[0] for p in mapper.column_attrs
               if len(p.columns) == 1 and p.columns[0].table is table}
    if not set(match) | set(defaults) <= columns.keys():
        raise ValueError("Expected local model columns")
    protected = {mapper.get_property_by_column(c).key for c in mapper.primary_key} | {"deleted_at"}
    if protected.intersection(defaults) or "deleted_at" in match:
        raise ValueError("Protected fields")
    keys = {columns[k].key for k in match}
    unique = [{c.key for c in table.primary_key.columns}]
    unique.extend({c.key for c in constraint.columns} for constraint in table.constraints
                  if isinstance(constraint, UniqueConstraint))
    if keys not in unique:
        raise ValueError("Lookup requires a declared unique constraint")
    if not session.in_transaction() or not session.is_active or session.new or session.dirty or session.deleted:
        raise RuntimeError("Clean active transaction required")
    dialect = session.get_bind(mapper=mapper).dialect.name
    if dialect not in ("sqlite", "postgresql", "mysql", "mariadb"):
        raise ValueError("Unsupported create-or-first dialect")
    try:
        with savepoint(session):
            instance = model(**match, **defaults)
            session.add(instance)
            session.flush()
        return instance
    except IntegrityError as exc:
        if exc.connection_invalidated:
            raise
        original = exc.orig
        if dialect == "sqlite":
            duplicate = (isinstance(original, sqlite3.IntegrityError) and
                         getattr(original, "sqlite_errorcode", None) in
                         (sqlite3.SQLITE_CONSTRAINT_UNIQUE, sqlite3.SQLITE_CONSTRAINT_PRIMARYKEY))
        elif dialect == "postgresql":
            duplicate = (getattr(original, "sqlstate", None) or getattr(original, "pgcode", None)) == "23505"
        else:
            duplicate = bool(original.args and original.args[0] == 1062)
        if not duplicate:
            raise
        found = _lookup(model, session, match, allowed).first()
        if found is None:
            raise
        return found


def update_or_create(model, session, match, values, *, allowed):
    allowed=_allowed_fields(allowed)
    _validate_model_fill(model, values, allowed)
    query = _lookup(model, session, match, allowed)
    if set(match) & set(values):
        raise ValueError("Updates cannot override lookup")
    found = query.first()
    if found is None:
        found = model(**match)
        fill(found, values, allowed=allowed)
        session.add(found)
    else:
        fill(found, values, allowed=allowed)
    session.flush()
    return found


def trashed(instance):
    return isinstance(instance, SoftDeletes) and instance.deleted_at is not None

def identity(instance):
    return inspect(instance).identity

def is_persistent(instance):
    return inspect(instance).persistent

def is_pending(instance):
    return inspect(instance).pending

def is_transient(instance):
    return inspect(instance).transient

def is_detached(instance):
    return inspect(instance).detached

def is_deleted(instance):
    state=inspect(instance)
    return state.deleted or (state.session is not None and instance in state.session.deleted)

def changed_fields(instance):
    return tuple(dirty_values(instance))

def field_history(instance,name):
    column(type(instance),name)
    history=inspect(instance).attrs[name].history
    return {'added':tuple(history.added),'deleted':tuple(history.deleted),'unchanged':tuple(history.unchanged)}

def loaded_fields(instance):
    state=inspect(instance)
    return tuple(attr.key for attr in state.mapper.column_attrs if attr.key not in state.unloaded)

def unloaded_fields(instance):
    state=inspect(instance)
    return tuple(attr.key for attr in state.mapper.column_attrs if attr.key in state.unloaded)


def _selected_columns(instance, names):
    if not isinstance(names, (tuple, list)) or not 1 <= len(names) <= 100 or any(not isinstance(name,str) for name in names) or len(set(names)) != len(names):
        raise ValueError("Expected unique selected fields")
    for name in names:
        column(type(instance), name)
    return tuple(names)


def loaded_snapshot(instance, names):
    """Copy selected loaded columns without causing lazy database reads."""
    from copy import deepcopy
    from sqlalchemy.orm.attributes import NO_VALUE
    state = inspect(instance)
    selected = _selected_columns(instance, names)
    result = {}
    for name in selected:
        value = state.attrs[name].loaded_value
        if value is NO_VALUE:
            raise ValueError("Selected field is not loaded")
        result[name] = deepcopy(value)
    return result


def selected_history(instance, names):
    from copy import deepcopy
    return {name: deepcopy(field_history(instance, name)) for name in _selected_columns(instance, names)}


def loaded_field_changes(instance, names):
    """Describe changed selected fields without loading expired values."""
    state = inspect(instance)
    return tuple(name for name in _selected_columns(instance, names) if state.attrs[name].history.has_changes())


def require_loaded_fields(instance, names):
    state = inspect(instance)
    if any(name in state.unloaded for name in _selected_columns(instance, names)):
        raise ValueError("Selected field is not loaded")
    return instance


def refresh_fields(instance, session, names):
    _active(instance, session)
    names = _selected_columns(instance, names)
    session.refresh(instance, attribute_names=list(names))
    return instance


def expire_fields(instance, session, names):
    _active(instance, session)
    names = _selected_columns(instance, names)
    if any(inspect(instance).attrs[name].history.has_changes() for name in names):
        raise ValueError("Cannot expire unflushed changes")
    session.expire(instance, list(names))
    return instance


def compare_loaded_snapshot(instance, expected):
    if not isinstance(expected, dict) or not expected:
        raise ValueError("Expected selected values")
    actual = loaded_snapshot(instance, list(expected))
    return tuple(name for name in expected if type(actual[name]) is not type(expected[name]) or actual[name] != expected[name])


def fill_if_unchanged(instance, expected, values, *, allowed):
    """Apply authorized values only when selected in-memory columns still match."""
    allowed = _allowed_fields(allowed)
    _validate_fill(instance, values, allowed)
    if compare_loaded_snapshot(instance, expected):
        return False
    fill(instance, values, allowed=allowed)
    return True


def persistent_identity_dict(instance):
    state = inspect(instance)
    if state.identity is None:
        raise ValueError("Model does not have a persistent identity")
    return {state.mapper.get_property_by_column(col).key: value for col, value in zip(state.mapper.primary_key, state.identity, strict=True)}


def lifecycle_state(instance):
    state = inspect(instance)
    if is_deleted(instance):
        return "deleted"
    if state.transient:
        return "transient"
    if state.pending:
        return "pending"
    if state.persistent:
        return "persistent"
    if state.detached:
        return "detached"
    raise ValueError("Unknown model lifecycle state")


def restore_loaded_changes(instance, names):
    """Restore selected scalar fields with known original values, without SQL."""
    state = inspect(instance)
    selected = _selected_columns(instance, names)
    prepared = {}
    for name in selected:
        history = state.attrs[name].history
        if not history.has_changes():
            continue
        if name in state.unloaded or len(history.deleted) != 1:
            raise ValueError("Original field value is unavailable")
        prepared[name] = history.deleted[0]
    for name, value in prepared.items():
        setattr(instance, name, value)
    return tuple(prepared)

def preview_loaded_changes(instance, names):
    """Report scalar changes without triggering lazy loads or exposing hidden fields."""
    from copy import deepcopy
    state = inspect(instance)
    selected = _selected_columns(instance,names)
    hidden = set(getattr(type(instance),"__hidden__",())) | {"password_hash","secret","digest"}
    if hidden.intersection(selected):
        raise ValueError("Hidden field")
    result={}
    for name in selected:
        history=state.attrs[name].history
        if not history.has_changes():
            continue
        result[name]={"original_known":len(history.deleted)==1,
                      "original":deepcopy(history.deleted[0]) if len(history.deleted)==1 else None,
                      "current_known":len(history.added)==1,
                      "current":deepcopy(history.added[0]) if len(history.added)==1 else None}
    return result

def loaded_state_report(instance, names):
    """Describe selected column load and dirty states without fetching values."""
    state=inspect(instance)
    selected=_selected_columns(instance,names)
    return {name: {"loaded": name not in state.unloaded,
                   "expired": name in state.expired_attributes,
                   "dirty": state.attrs[name].history.has_changes()}
            for name in selected}

def require_clean_fields(instance, names):
    """Reject unloaded or modified fields before a selected-column operation."""
    state=inspect(instance)
    selected=_selected_columns(instance,names)
    if any(name in state.unloaded or state.attrs[name].history.has_changes() for name in selected):
        raise ValueError("Selected fields must be loaded and clean")
    return instance
