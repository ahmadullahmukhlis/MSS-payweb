from pyweb.schema import Blueprint
import sqlalchemy as sa

def test_small_integer():
    b=Blueprint('items')
    assert isinstance(b.small_integer('v').column.type,sa.SmallInteger)

def test_float():
    b=Blueprint('items')
    assert isinstance(b.float('v').column.type,sa.Float)

def test_double():
    b=Blueprint('items')
    assert isinstance(b.double('v').column.type,sa.Double)

def test_binary():
    b=Blueprint('items')
    assert isinstance(b.binary('v',32).column.type,sa.LargeBinary)

def test_char():
    b=Blueprint('items')
    assert isinstance(b.char('v',4).column.type,sa.CHAR)

def test_time():
    b=Blueprint('items')
    assert isinstance(b.time('v').column.type,sa.Time)

def test_datetime():
    b=Blueprint('items')
    assert isinstance(b.datetime('v').column.type,sa.DateTime)

def test_interval():
    b=Blueprint('items')
    assert isinstance(b.interval('v').column.type,sa.Interval)

def test_enum():
    b=Blueprint('items')
    assert isinstance(b.enum('v',['a','b'],constraint_name='allowed_v').column.type,sa.Enum)

def test_unicode_string():
    b=Blueprint('items')
    assert isinstance(b.unicode_string('v',32).column.type,sa.Unicode)
