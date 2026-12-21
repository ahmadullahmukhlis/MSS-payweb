"""Explicit model lifecycle helpers; callers authorize all writes."""
from sqlalchemy import inspect
from sqlalchemy.orm import object_session
from .database import SoftDeletes
from .orm_tools import column


def _active(model, session):
    if object_session(model) is not session or not inspect(model).persistent or model in session.deleted:
        raise ValueError("Expected persistent model in current session")


def _fields(model, values, allowed):
    if not isinstance(values, dict) or not set(values) <= set(allowed):
        raise ValueError("Invalid fields")
    for name in values:
        column(model, name)
    return values


def fill(instance, values, *, allowed):
    _fields(type(instance), values, allowed)
    mapper = inspect(type(instance))
    protected = {mapper.get_property_by_column(c).key for c in mapper.primary_key} | {"deleted_at"}
    if protected.intersection(values):
        raise ValueError("Protected fields")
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
    names = set(allowed)
    if names & protected:
        raise ValueError("Cannot copy identity or lifecycle fields")
    values = {name: getattr(instance, name) for name in names if column(type(instance), name) is not None}
    _fields(type(instance), overrides or {}, names)
    values.update(overrides or {})
    return type(instance)(**values)


def _lookup(model, session, match, allowed):
    _fields(model, match, allowed)
    if not match:
        raise ValueError("Expected nonempty lookup")
    return model.query(session).filter(*(column(model, name) == value for name, value in match.items()))


def first_or_new(model, session, match, defaults=None, *, allowed):
    query = _lookup(model, session, match, allowed)
    defaults = _fields(model, defaults or {}, allowed)
    if set(match) & set(defaults):
        raise ValueError("Defaults cannot override lookup")
    found = query.first()
    return found if found is not None else model(**match, **defaults)


def first_or_create(model, session, match, defaults=None, *, allowed):
    instance = first_or_new(model, session, match, defaults, allowed=allowed)
    if inspect(instance).transient:
        session.add(instance)
        session.flush()
    return instance


def update_or_create(model, session, match, values, *, allowed):
    query = _lookup(model, session, match, allowed)
    _fields(model, values, allowed)
    if set(match) & set(values):
        raise ValueError("Updates cannot override lookup")
    found = query.first()
    if found is None:
        return model.create(session, **match, **values)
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
