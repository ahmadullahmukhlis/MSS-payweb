from pyweb.schema import Blueprint

def test_uuid_primary():
    import sqlalchemy as sa
    b=Blueprint('items')
    assert b.uuid_primary().column.primary_key

def test_foreign_id():
    import sqlalchemy as sa
    b=Blueprint('items')
    assert b.foreign_id('user_id','users',constraint_name='fk_user').column.name=='user_id'

def test_foreign_uuid():
    import sqlalchemy as sa
    b=Blueprint('items')
    assert isinstance(b.foreign_uuid('user_id','users',constraint_name='fk_user').column.type,sa.Uuid)

def test_morphs():
    import sqlalchemy as sa
    b=Blueprint('items')
    assert b.morphs('subject',index_name='idx_subject')[0].column.name=='subject_type'

def test_uuid_morphs():
    import sqlalchemy as sa
    b=Blueprint('items')
    assert isinstance(b.uuid_morphs('subject',index_name='idx_subject')[1].column.type,sa.Uuid)

def test_remember_token():
    import sqlalchemy as sa
    b=Blueprint('items')
    assert b.remember_token().column.nullable

def test_unsigned_integer():
    import sqlalchemy as sa
    b=Blueprint('items')
    assert b.unsigned_integer('qty',constraint_name='ck_qty').column.name=='qty' and len(b.items)==2

def test_unsigned_big_integer():
    import sqlalchemy as sa
    b=Blueprint('items')
    assert isinstance(b.unsigned_big_integer('qty',constraint_name='ck_qty').column.type,sa.BigInteger)

def test_json_nullable():
    import sqlalchemy as sa
    b=Blueprint('items')
    assert b.json_nullable('meta').column.nullable

def test_column_names():
    import sqlalchemy as sa
    b=Blueprint('items')
    assert (b.id() and b.column_names()==('id',))
