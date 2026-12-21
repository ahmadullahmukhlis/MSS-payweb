from sqlalchemy import select,literal
from pyweb.orm_query_conditional_scopes import scope_registry, scope_defaults, scope_restrict, scope_compose, scope_chain, scope_when, scope_validate_values, scope_query_checked, scope_authorized, scope_changes

def test_scope_registry():
    stmt=select(1);reg={'active':lambda s,v:s.where(literal(v))}
    assert tuple(scope_registry(reg))==('active',)


def test_scope_defaults():
    stmt=select(1);reg={'active':lambda s,v:s.where(literal(v))}
    assert scope_defaults(reg,{}, {'active':True})=={'active':True}


def test_scope_restrict():
    stmt=select(1);reg={'active':lambda s,v:s.where(literal(v))}
    assert scope_restrict(reg,[])=={}


def test_scope_compose():
    stmt=select(1);reg={'active':lambda s,v:s.where(literal(v))}
    assert scope_compose(reg,{})==reg


def test_scope_chain():
    stmt=select(1);reg={'active':lambda s,v:s.where(literal(v))}
    assert 'WHERE' in str(scope_chain(reg['active'])(stmt,True))


def test_scope_when():
    stmt=select(1);reg={'active':lambda s,v:s.where(literal(v))}
    assert scope_when(lambda v:False,reg['active'])(stmt,True) is stmt


def test_scope_validate_values():
    stmt=select(1);reg={'active':lambda s,v:s.where(literal(v))}
    assert scope_validate_values(reg,{'active':True},{'active':lambda v:type(v) is bool})=={'active':True}


def test_scope_query_checked():
    stmt=select(1);reg={'active':lambda s,v:s.where(literal(v))}
    assert 'WHERE' in str(scope_query_checked(stmt,reg,{'active':True},{}))


def test_scope_authorized():
    stmt=select(1);reg={'active':lambda s,v:s.where(literal(v))}
    assert 'WHERE' in str(scope_authorized(stmt,reg,{'active':True},actor=1,authorize=lambda *a:True))


def test_scope_changes():
    stmt=select(1);reg={'active':lambda s,v:s.where(literal(v))}
    assert scope_changes({},reg)['added']==('active',)
