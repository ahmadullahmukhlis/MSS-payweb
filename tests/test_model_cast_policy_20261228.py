import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.eloquent import EloquentModel
from pyweb import orm_attribute_cast_registry as m

class Entry(EloquentModel):
    __tablename__="model_cast_acceptance"
    __fillable__=("count","private","id")
    __hidden__=("private",)
    id:Mapped[int]=mapped_column(primary_key=True)
    count:Mapped[int]
    private:Mapped[str]

def registry():return m.AttributeCasts({"count":int,"id":int,"private":str},{"count":str,"id":str,"private":str})
def allow(*args):return True

def test_model_inbound_and_outbound():
    row=Entry(id=1,count=1,private="x")
    m.decode_model_attributes(row,registry(),{"count":"12"},actor=1,authorize=allow,roundtrip=True)
    assert row.count==12
    assert m.encode_model_attributes(row,registry(),["count","private"],actor=1,authorize=allow)=={"count":"12"}

def test_protected_fields_before_callback():
    row=Entry(id=1,count=1,private="x")
    for fields in ({"id":"2"},{"private":"new"}):
        with pytest.raises(ValueError):m.decode_model_attributes(row,registry(),fields,actor=1,authorize=lambda *_:pytest.fail("authorization"))

def test_denied_cast_does_not_mutate_model():
    row=Entry(id=1,count=1)
    with pytest.raises(PermissionError):m.decode_model_attributes(row,registry(),{"count":"2"},actor=1,authorize=lambda *_:False)
    assert row.count==1

def test_required_snapshot_and_lossless():
    row=Entry(id=1,count=1)
    with pytest.raises(ValueError):m.decode_model_attributes(row,registry(),{"count":"02"},actor=1,authorize=allow,roundtrip=True)
    assert row.count==1

def test_malformed_cast_inventory():
    c=m.CastRegistry({"x":int})
    for fields in ([[]],["x","x"]):
        with pytest.raises(ValueError):c.select_casts(fields)
    with pytest.raises(ValueError):c.cast_batch(None)
