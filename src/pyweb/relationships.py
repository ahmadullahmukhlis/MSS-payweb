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
    from .orm_tools import predicate
    if not isinstance(criteria,(list,tuple)) or len(criteria)>32:
        raise ValueError("Invalid relationship criteria")
    conditions=[predicate(condition) for condition in criteria]
    if issubclass(target,SoftDeletes) and not include_deleted:
        conditions.append(target.deleted_at.is_(None))
    return relationship,getattr(model,name),and_(true(),*conditions)


def _path(name):
    if not isinstance(name,str) or not 1<=len(name.split('.'))<=8 or any(not part for part in name.split('.')):
        raise ValueError('Invalid relationship path')
    return name.split('.')


def related_predicate(model,name,criteria=(),*,include_deleted=False):
    head,*tail=_path(name)
    relationship,attribute,condition=_relationship(model,head,criteria if not tail else (),include_deleted)
    if tail:
        condition=and_(condition,related_predicate(relationship.mapper.class_,'.'.join(tail),criteria,include_deleted=include_deleted))
    return attribute.any(condition) if relationship.uselist else attribute.has(condition)


def related_loader(model,name,criteria=(),*,include_deleted=False):
    parts=_path(name)
    loader=None
    for index,part in enumerate(parts):
        relationship,attribute,condition=_relationship(model,part,criteria if index==len(parts)-1 else (),include_deleted)
        attribute=attribute.and_(condition)
        loader=selectinload(attribute) if loader is None else loader.selectinload(attribute)
        model=relationship.mapper.class_
    return loader

def related_filter_loader(model,name,criteria=(),*,session,include_deleted=False):
    """Build existence and matching eager-load expressions from one scoped plan.

    Apply target global scopes at every hop. For nested paths, eagerly load
    only branches which satisfy the remaining relationship predicate.
    """
    from .orm_tools import global_predicates,predicate
    if session is None:raise ValueError("Session required")
    if not isinstance(criteria,(list,tuple)) or len(criteria)>32:raise ValueError("Invalid relationship criteria")
    criteria=tuple(predicate(v) for v in criteria)
    plan=[]
    for index,part in enumerate(_path(name)):
        relationship,attribute,condition=_relationship(model,part,criteria if index==len(_path(name))-1 else (),include_deleted)
        target=relationship.mapper.class_
        condition=and_(condition,*global_predicates(target,session))
        plan.append((relationship,attribute,condition))
        model=target
    child=None
    matched=[]
    for relationship,attribute,condition in reversed(plan):
        if child is not None:condition=and_(condition,child)
        child=attribute.any(condition) if relationship.uselist else attribute.has(condition)
        matched.append(attribute.and_(condition))
    loader=None
    for attribute in reversed(matched):
        loader=selectinload(attribute) if loader is None else loader.selectinload(attribute)
    return child,loader
