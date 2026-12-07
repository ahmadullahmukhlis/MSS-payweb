"""Explicit transactional mutation of simple two-column association tables."""
from sqlalchemy import Table, inspect, select, insert, delete
from sqlalchemy.orm import object_session
from .database import SoftDeletes


def _identity(session, obj, model, *, active=True):
    if not isinstance(obj,model) or object_session(obj) is not session or not inspect(obj).persistent or obj in session.deleted:
        raise ValueError('Expected a persistent model in the current session')
    if active and isinstance(obj,SoftDeletes) and obj.deleted_at is not None:
        raise ValueError('Deleted models cannot be attached')
    return inspect(obj).identity[0]


def _mapping(parent,name):
    mapper=inspect(type(parent))
    if not isinstance(name,str) or name not in mapper.relationships:raise ValueError('Unknown relationship')
    rel=mapper.relationships[name];table=rel.secondary
    if rel.viewonly or not rel.uselist or not isinstance(table,Table) or len(table.columns)!=2 or len(table.primary_key.columns)!=2 or len(mapper.primary_key)!=1 or len(rel.mapper.primary_key)!=1 or len(rel.synchronize_pairs)!=1 or len(rel.secondary_synchronize_pairs)!=1:
        raise ValueError('Expected a simple two-column many-to-many relationship')
    left,lp=rel.synchronize_pairs[0];right,rp=rel.secondary_synchronize_pairs[0]
    if not left.shares_lineage(mapper.primary_key[0]) or not right.shares_lineage(rel.mapper.primary_key[0]) or lp is rp or lp.table is not table or rp.table is not table or not rel.primaryjoin.compare(left==lp) or not rel.secondaryjoin.compare(right==rp):
        raise ValueError('Custom association joins are unsupported')
    return rel,table,lp,rp,left


def _change(session,parent,name,targets,mode):
    rel,table,lp,rp,parent_pk=_mapping(parent,name)
    ident=_identity(session,parent,type(parent))
    desired=set()
    for index,target in enumerate(targets):
        if index>=500:raise ValueError('Too many association targets')
        desired.add(_identity(session,target,rel.mapper.class_,active=mode!='detach'))
    session.flush()
    # Server databases serialize cooperating helper calls by locking the parent row.
    session.execute(select(parent_pk).where(parent_pk==ident).with_for_update()).one()
    existing=set(session.scalars(select(rp).where(lp==ident).with_for_update()))
    added=desired-existing if mode!='detach' else set()
    removed=(existing-desired if mode=='sync' else existing&desired if mode=='detach' else set())
    removed_ids=list(removed)
    for offset in range(0,len(removed_ids),500):
        session.execute(delete(table).where(lp==ident,rp.in_(removed_ids[offset:offset+500])))
    if added:session.execute(insert(table),[{lp.key:ident,rp.key:value} for value in added])
    # Flush first, then expire loaded collections on both sides (including removed targets).
    session.expire_all()
    return {'attached':len(added),'detached':len(removed)}


def attach(session,parent,name,*targets):return _change(session,parent,name,targets,'attach')
def detach(session,parent,name,*targets):return _change(session,parent,name,targets,'detach')
def sync(session,parent,name,targets):return _change(session,parent,name,targets,'sync')
