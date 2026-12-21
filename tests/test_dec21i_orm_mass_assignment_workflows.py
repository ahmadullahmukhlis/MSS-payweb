from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column
from pyweb.orm_mass_assignment_policy import AssignmentPolicy
class Base(DeclarativeBase): pass
class User(Base):
    __tablename__='assignment_test'
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]
from pyweb.orm_mass_assignment_policy import assignment_fields, assignment_rejected, assignment_require, assignment_defaults, assignment_restrict, assignment_intersect, assignment_batch, assignment_changes, assignment_transform, assign_model

def test_assignment_fields():
    p=AssignmentPolicy(['name','admin'],guarded=['admin'])
    assert assignment_fields(p)==('name',)


def test_assignment_rejected():
    p=AssignmentPolicy(['name','admin'],guarded=['admin'])
    assert assignment_rejected(p,{'admin':True})==('admin',)


def test_assignment_require():
    p=AssignmentPolicy(['name','admin'],guarded=['admin'])
    assert assignment_require(p,{'name':'a'},['name'])=={'name':'a'}


def test_assignment_defaults():
    p=AssignmentPolicy(['name','admin'],guarded=['admin'])
    assert assignment_defaults(p,{}, {'name':'a'})=={'name':'a'}


def test_assignment_restrict():
    p=AssignmentPolicy(['name','admin'],guarded=['admin'])
    assert assignment_fields(assignment_restrict(p,[]))==()


def test_assignment_intersect():
    p=AssignmentPolicy(['name','admin'],guarded=['admin'])
    assert assignment_fields(assignment_intersect(p,AssignmentPolicy(['name'])))==('name',)


def test_assignment_batch():
    p=AssignmentPolicy(['name','admin'],guarded=['admin'])
    assert assignment_batch(p,[{'name':'a'}])==({'name':'a'},)


def test_assignment_changes():
    p=AssignmentPolicy(['name','admin'],guarded=['admin'])
    assert assignment_changes(p,{'name':'a'},{'name':'b'})['updated']=={'name':'b'}


def test_assignment_transform():
    p=AssignmentPolicy(['name','admin'],guarded=['admin'])
    assert assignment_transform(p,{'name':'a'},{'name':str.upper})=={'name':'A'}


def test_assign_model():
    p=AssignmentPolicy(['name','admin'],guarded=['admin'])
    assert assign_model(p,User(),{'name':'a'}).name=='a'
