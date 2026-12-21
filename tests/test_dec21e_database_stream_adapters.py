from pyweb.database_query_stream_budget import stream_mappings,stream_scalars,stream_ndjson,stream_count,stream_first,stream_map,stream_filter,stream_reduce,stream_each,stream_csv

def test_stream_mappings():
    from sqlalchemy import create_engine,select,literal
    from sqlalchemy.orm import Session
    s=Session(create_engine('sqlite://'))
    q=select(literal(1).label('n'))
    assert list(stream_mappings(s,q))==[{'n':1}]

def test_stream_scalars():
    from sqlalchemy import create_engine,select,literal
    from sqlalchemy.orm import Session
    s=Session(create_engine('sqlite://'))
    q=select(literal(1).label('n'))
    assert list(stream_scalars(s,q))==[1]

def test_stream_ndjson():
    from sqlalchemy import create_engine,select,literal
    from sqlalchemy.orm import Session
    s=Session(create_engine('sqlite://'))
    q=select(literal(1).label('n'))
    assert list(stream_ndjson(s,q))==['{"n":1}\n']

def test_stream_count():
    from sqlalchemy import create_engine,select,literal
    from sqlalchemy.orm import Session
    s=Session(create_engine('sqlite://'))
    q=select(literal(1).label('n'))
    assert stream_count(s,q)==1

def test_stream_first():
    from sqlalchemy import create_engine,select,literal
    from sqlalchemy.orm import Session
    s=Session(create_engine('sqlite://'))
    q=select(literal(1).label('n'))
    assert stream_first(s,q)[0]==1

def test_stream_map():
    from sqlalchemy import create_engine,select,literal
    from sqlalchemy.orm import Session
    s=Session(create_engine('sqlite://'))
    q=select(literal(1).label('n'))
    assert list(stream_map(s,q,lambda row:row[0]+1))==[2]

def test_stream_filter():
    from sqlalchemy import create_engine,select,literal
    from sqlalchemy.orm import Session
    s=Session(create_engine('sqlite://'))
    q=select(literal(1).label('n'))
    assert list(stream_filter(s,q,lambda row:False))==[]

def test_stream_reduce():
    from sqlalchemy import create_engine,select,literal
    from sqlalchemy.orm import Session
    s=Session(create_engine('sqlite://'))
    q=select(literal(1).label('n'))
    assert stream_reduce(s,q,lambda acc,row:acc+row[0],0)==1

def test_stream_each():
    from sqlalchemy import create_engine,select,literal
    from sqlalchemy.orm import Session
    s=Session(create_engine('sqlite://'))
    q=select(literal(1).label('n'))
    assert stream_each(s,q,lambda row:None)==1

def test_stream_csv():
    from sqlalchemy import create_engine,select,literal
    from sqlalchemy.orm import Session
    s=Session(create_engine('sqlite://'))
    q=select(literal(1).label('n'))
    assert list(stream_csv(s,q))==['1\n']
