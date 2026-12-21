from pyweb.orm_attribute_changes import AttributeChanges
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column
class Base(DeclarativeBase): pass
class User(Base):
    __tablename__='attribute_tracker_test'
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]
from pyweb.orm_attribute_changes import original_attributes, attribute_original, attribute_delta, attribute_changed_keys, attribute_is_dirty, restore_attributes, sync_attribute_subset, attribute_change_report, attribute_change_guard, attribute_tracker_for_model

def test_original_attributes():
    c=AttributeChanges({'a':1})
    assert original_attributes(c)=={'a':1}


def test_attribute_original():
    c=AttributeChanges({'a':1})
    assert attribute_original(c,'a')==1


def test_attribute_delta():
    c=AttributeChanges({'a':1})
    assert attribute_delta(c,{'a':2})=={'updated':{'a':2},'removed':()}


def test_attribute_changed_keys():
    c=AttributeChanges({'a':1})
    assert attribute_changed_keys(c,{'b':2})==('b','a')


def test_attribute_is_dirty():
    c=AttributeChanges({'a':1})
    assert attribute_is_dirty(c,{'a':2},'a')


def test_restore_attributes():
    c=AttributeChanges({'a':1})
    assert restore_attributes(c,{'a':2,'b':3},['a'])=={'a':1,'b':3}


def test_sync_attribute_subset():
    c=AttributeChanges({'a':1})
    assert not sync_attribute_subset(c,{'a':2},['a']).changed({'a':2})


def test_attribute_change_report():
    c=AttributeChanges({'a':1})
    assert attribute_change_report(c,{'a':2})['updated']==('a',)


def test_attribute_change_guard():
    c=AttributeChanges({'a':1})
    assert attribute_change_guard(c,{'a':2},['a'])['updated']=={'a':2}


def test_attribute_tracker_for_model():
    c=AttributeChanges({'a':1})
    assert attribute_tracker_for_model(User(name='a'),['name']).dirty({'name':'b'})=={'name':'b'}
