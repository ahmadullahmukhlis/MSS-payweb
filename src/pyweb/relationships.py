"""Relationship filters and explicitly constrained eager loading."""
from sqlalchemy import inspect,and_,true
from sqlalchemy.orm import selectinload
from .database import SoftDeletes


def _relationship(model,name,criteria,include_deleted):
    if not isinstance(name,str) or name not in inspect(model).relationships:
        raise ValueError('Unknown mapped relationship')
    if type(include_deleted) is not bool:
        raise TypeError('Expected boolean include_deleted')
    relationship=inspect(model).relationships[name]
    target=relationship.mapper.class_
    conditions=list(criteria)
    if issubclass(target,SoftDeletes) and not include_deleted:
        conditions.append(target.deleted_at.is_(None))
    return relationship,getattr(model,name),and_(true(),*conditions)


def related_predicate(model,name,criteria=(),*,include_deleted=False):
    relationship,attribute,condition=_relationship(model,name,criteria,include_deleted)
    return attribute.any(condition) if relationship.uselist else attribute.has(condition)


def related_loader(model,name,criteria=(),*,include_deleted=False):
    _,attribute,condition=_relationship(model,name,criteria,include_deleted)
    return selectinload(attribute.and_(condition))
