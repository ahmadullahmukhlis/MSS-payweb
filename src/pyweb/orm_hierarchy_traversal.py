"""Bounded traversal of a self-referential integer-key hierarchy."""
from dataclasses import dataclass
from sqlalchemy import Integer, inspect, select
from .database import Query
from .orm_tools import sync_call, column


@dataclass(frozen=True)
class HierarchyNode:
    id: int
    parent_id: int | None
    depth: int


class Hierarchy:
    def __init__(self,query,parent_field,*,actor,authorize,max_depth=32,max_nodes=1000):
        if not isinstance(query,Query) or actor is None or not callable(authorize):
            raise ValueError("Expected scoped query and authorization policy")
        if (type(max_depth) is not int or not 0<=max_depth<=100
                or type(max_nodes) is not int or not 1<=max_nodes<=10000):
            raise ValueError("Invalid hierarchy budget")
        mapper=inspect(query.model)
        if len(mapper.primary_key)!=1 or not isinstance(mapper.primary_key[0].type,Integer):
            raise ValueError("Single integer primary key required")
        key=mapper.primary_key[0]
        parent=column(query.model,parent_field)
        prop=mapper.column_attrs[parent_field]
        if (len(prop.columns)!=1 or prop.columns[0] is key
                or not isinstance(prop.columns[0].type,Integer)
                or not any(fk.column is key for fk in prop.columns[0].foreign_keys)):
            raise ValueError("Expected mapped self-referential foreign key")
        stmt=query._select()
        if (stmt._limit_clause is not None or stmt._offset_clause is not None or stmt._fetch_clause is not None
                or len(stmt._group_by_clauses) or len(stmt._having_criteria)):
            raise ValueError("Hierarchy requires an unpaginated row scope")
        self.base=stmt.with_only_columns(key.label("node_id"),parent.label("parent_id"),
                        maintain_column_froms=True).order_by(None).distinct().subquery()
        self.session=query.session
        self.actor,self.authorize=actor,authorize
        self.max_depth,self.max_nodes=max_depth,max_nodes

    def _read(self,condition,limit):
        return self.session.execute(select(self.base.c.node_id,self.base.c.parent_id)
                .where(condition).order_by(self.base.c.node_id).limit(limit)).all()

    def _root(self,identity):
        if type(identity) is not int:
            raise ValueError("Invalid hierarchy identity")
        rows=self._read(self.base.c.node_id==identity,2)
        if len(rows)!=1:
            raise LookupError("Hierarchy root unavailable")
        return self._node(rows[0],0)

    def _node(self,row,depth):
        node=HierarchyNode(row[0],row[1],depth)
        if sync_call(self.authorize,self.actor,node) is not True:
            raise PermissionError("Hierarchy access denied")
        return node

    def descendants(self,identity,*,include_root=False):
        if type(include_root) is not bool:
            raise ValueError("Invalid root policy")
        root=self._root(identity)
        seen={root.id}
        result=[root]
        frontier=[root.id]
        for depth in range(1,self.max_depth+2):
            next_frontier=[]
            for offset in range(0,len(frontier),200):
                remaining=self.max_nodes-len(result)
                rows=self._read(self.base.c.parent_id.in_(frontier[offset:offset+200]),
                                remaining+1)
                if not rows:
                    continue
                if depth>self.max_depth or len(rows)>remaining:
                    raise ValueError("Hierarchy budget exceeded")
                for row in rows:
                    if row[0] in seen:
                        raise ValueError("Hierarchy cycle")
                    seen.add(row[0])
                    node=self._node(row,depth)
                    result.append(node)
                    next_frontier.append(node.id)
            if not next_frontier:
                break
            frontier=sorted(next_frontier)
        return tuple(sorted(result if include_root else result[1:],key=lambda n:(n.depth,n.id)))

    def ancestors(self,identity,*,include_root=False):
        if type(include_root) is not bool:
            raise ValueError("Invalid root policy")
        root=self._root(identity)
        result=[root]
        seen={root.id}
        current=root
        while current.parent_id is not None:
            rows=self._read(self.base.c.node_id==current.parent_id,2)
            if not rows:
                break  # Scope boundary: never traverse through invisible rows.
            if len(rows)!=1 or rows[0][0] in seen:
                raise ValueError("Hierarchy cycle or ambiguous parent")
            if len(result)>=self.max_nodes or current.depth>=self.max_depth:
                raise ValueError("Hierarchy budget exceeded")
            current=self._node(rows[0],current.depth+1)
            seen.add(current.id)
            result.append(current)
        return tuple(result if include_root else result[1:])


    def descendant_levels(self,identity,*,include_root=False):
        """Group already authorized descendants by traversal depth."""
        rows=self.descendants(identity,include_root=include_root)
        levels={}
        for node in rows:
            levels.setdefault(node.depth,[]).append(node)
        return {depth:tuple(nodes) for depth,nodes in levels.items()}

    def descendant_report(self,identity,*,include_root=False):
        levels=self.descendant_levels(identity,include_root=include_root)
        return {"count":sum(len(nodes) for nodes in levels.values()),
                "maximum_depth":max(levels,default=0),
                "level_counts":{depth:len(nodes) for depth,nodes in levels.items()}}
