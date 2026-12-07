"""Correlated aggregates over declared SQLAlchemy relationships."""
from dataclasses import dataclass
import inspect as python_inspect
import operator
import re
from sqlalchemy import inspect, select, func, Integer, Numeric
from sqlalchemy.orm import aliased
from sqlalchemy.sql.elements import ColumnElement
from .database import SoftDeletes


@dataclass(frozen=True)
class RelationStat:
    name: str
    operation: str = 'count'
    column: str | None = None
    predicate: object = None
    include_deleted: bool = False

    def expression(self,model):
        if not isinstance(self.name,str) or self.name not in inspect(model).relationships:
            raise ValueError('Expected a direct mapped relationship')
        if self.operation not in ('count','exists','sum','avg','min','max') or type(self.include_deleted) is not bool:
            raise ValueError('Invalid aggregate options')
        relationship=inspect(model).relationships[self.name]
        target=relationship.mapper.class_
        parent,related=aliased(model),aliased(target)
        keys=[inspect(model).get_property_by_column(c).key for c in inspect(model).primary_key]
        conditions=[getattr(parent,k)==getattr(model,k) for k in keys]
        if issubclass(target,SoftDeletes) and not self.include_deleted:
            conditions.append(related.deleted_at.is_(None))
        if self.predicate is not None:
            condition=self.predicate(related)
            if python_inspect.iscoroutine(condition):condition.close();raise TypeError('Expected synchronous predicate')
            if not isinstance(condition,ColumnElement):raise TypeError('Expected SQL predicate')
            conditions.append(condition)
        if self.operation in ('count','exists'):
            if self.column is not None:raise ValueError('Count/exists does not take a column')
            aggregate=func.count()
        else:
            if not isinstance(self.column,str) or self.column not in inspect(target).column_attrs:
                raise ValueError('Expected a related mapped column')
            column=getattr(related,self.column)
            if self.operation in ('sum','avg') and not isinstance(column.type,(Integer,Numeric)):
                raise ValueError('Expected a numeric related column')
            aggregate=getattr(func,self.operation)(column)
        if self.operation=='exists':
            return select(1).select_from(parent).join(getattr(parent,self.name).of_type(related)).where(*conditions).correlate(model).exists()
        return (select(aggregate).select_from(parent).join(getattr(parent,self.name).of_type(related))
                .where(*conditions).correlate(model).scalar_subquery())


def relation_stats(query,stats):
    if not 1<=len(stats)<=16 or any(not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]{0,63}',k) or not isinstance(v,RelationStat) for k,v in stats.items()):
        raise ValueError('Expected 1 to 16 named relation statistics')
    stmt=query._select().add_columns(*(v.expression(query.model).label(k) for k,v in stats.items()))
    return [(row[0],dict(zip(stats,row[1:],strict=True))) for row in query.session.execute(stmt).unique()]


def count_predicate(model,name,comparison,count,*,predicate=None,include_deleted=False):
    operations={'=':operator.eq,'!=':operator.ne,'>':operator.gt,'>=':operator.ge,'<':operator.lt,'<=':operator.le}
    if comparison not in operations or type(count) is not int or not 0<=count<2**63:
        raise ValueError('Invalid relation count comparison')
    return operations[comparison](RelationStat(name,predicate=predicate,include_deleted=include_deleted).expression(model),count)
