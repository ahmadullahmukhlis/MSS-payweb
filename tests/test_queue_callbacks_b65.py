import pytest
from pyweb.database import Database
from pyweb.queue import Job,Queue
from pyweb.queue_callbacks import reconcile,status
@pytest.fixture
def data():
    db=Database('sqlite://');Job.__table__.create(db.engine);q=Queue(db)
    q.register('item',lambda _:None);q.register('notify',lambda _:None)
    a=q.batch([('item',1)],on_success='notify')
    b=q.batch([('item',2)],on_success='notify')
    yield db,q,a,b
    db.engine.dispose()
def ready(data,g):
    from sqlalchemy import update
    with data[0].transaction() as s:s.execute(update(Job).where(Job.group_id==g,Job.chain_step.is_(None)).values(state='done'))

def test_contract_1(data):
    db,q,a,b=data;ready(data,a);ready(data,b);assert reconcile(db,group=a)==1 and status(db,b)['success']['state']=='callback_waiting'

def test_contract_2(data):
    db,q,a,b=data;ready(data,a);assert reconcile(db,group=a)==1 and status(db,a)['success']['state']=='pending'

def test_contract_3(data):
    db,q,a,b=data;ready(data,a);assert reconcile(db,group=b)==0 and status(db,a)['success']['state']=='callback_waiting'

def test_contract_4(data):
    db,q,a,b=data;assert reconcile(db,group=a)==0

def test_contract_5(data):
    db,q,a,b=data;ready(data,a);assert reconcile(db,group=a)==1 and reconcile(db,group=a)==0

def test_contract_6(data):
    db,q,a,b=data;ready(data,a);ready(data,b);assert reconcile(db)==2

def test_contract_7(data):
    db,q,a,b=data;assert reconcile(db,group='f'*32)==0

def test_contract_8(data):
    with pytest.raises(ValueError):reconcile(data[0],group='bad')

def test_contract_9(data):
    with pytest.raises(ValueError):reconcile(data[0],group=True)

def test_contract_10(data):
    with pytest.raises(ValueError):reconcile(data[0],limit=0,group=data[2])
