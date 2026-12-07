from enum import Enum
import pytest
from fastapi import Depends,HTTPException,Request
from fastapi.testclient import TestClient
from sqlalchemy.orm import Mapped,mapped_column
from pyweb import Application,Database,Model,SoftDeletes
from pyweb.bindings import model_binding,enum_binding


class BindingItem(SoftDeletes,Model):
    __tablename__='test_binding_items'
    id:Mapped[int]=mapped_column(primary_key=True)
    owner:Mapped[int]
    slug:Mapped[str]


class Category(str,Enum):
    fruits='fruits'
    people='people'


@pytest.fixture
def client(tmp_path):
    db=Database('sqlite:///'+str(tmp_path/'binding.db'))
    BindingItem.__table__.create(db.engine)
    with db.transaction() as s:
        BindingItem.create(s,id=1,owner=7,slug='visible')
        BindingItem.create(s,id=2,owner=8,slug='private')
        BindingItem.create(s,id=3,owner=7,slug='deleted').delete(s)
        BindingItem.create(s,id=4,owner=7,slug='duplicate')
        BindingItem.create(s,id=5,owner=7,slug='duplicate')
    def user(request:Request):
        if request.headers.get('X-Test-User')!='7':raise HTTPException(401,'Unauthorized')
        return {'id':7}
    def scope(query,user,request):return query.where('owner',user['id'])
    app=Application()
    @app.get('/items/{item}')
    def show(item=Depends(model_binding(db,BindingItem,'item',current_user=user,scope=scope))):
        return {'id':item.id}
    @app.get('/slugs/{slug}')
    def slug(item=Depends(model_binding(db,BindingItem,'slug',column='slug',current_user=user,scope=scope))):
        return {'id':item.id}
    @app.get('/archive/{item}')
    def archive(item=Depends(model_binding(db,BindingItem,'item',current_user=user,scope=scope,include_deleted=True))):
        return {'id':item.id}
    @app.get('/parents/{owner}/items/{slug}')
    def nested(item=Depends(model_binding(db,BindingItem,'slug',column='slug',current_user=user,
        scope=lambda q,u,r:q.where('owner',u['id']).where('owner',int(r.path_params['owner'])) if r.path_params['owner'].isdigit() and len(r.path_params['owner'])<10 else q.filter(False)))):
        return {'id':item.id}
    @app.get('/categories/{category}')
    def category(value=Depends(enum_binding(Category,'category'))):return {'category':value.value}
    with TestClient(app) as c:yield c
    db.engine.dispose()


def test_primary_keys_and_authentication(client):
    headers={'X-Test-User':'7'}
    assert client.get('/items/1').status_code==401
    assert client.get('/items/1',headers=headers).json()=={'id':1}
    for path in ('/items/2','/items/3','/items/999','/items/not-a-number','/items/9999999999999999999'):
        assert client.get(path,headers=headers).status_code==404


def test_custom_keys_and_nested_scope(client):
    headers={'X-Test-User':'7'}
    assert client.get('/slugs/visible',headers=headers).json()=={'id':1}
    assert client.get('/slugs/duplicate',headers=headers).status_code==404
    assert client.get('/parents/7/items/visible',headers=headers).json()=={'id':1}
    assert client.get('/parents/8/items/private',headers=headers).status_code==404
    assert client.get('/parents/8/items/visible',headers=headers).status_code==404


def test_deleted_records_and_enum(client):
    assert client.get('/archive/3',headers={'X-Test-User':'7'}).json()=={'id':3}
    assert client.get('/archive/2',headers={'X-Test-User':'7'}).status_code==404
    assert client.get('/categories/fruits').json()=={'category':'fruits'}
    assert client.get('/categories/unknown').status_code==404


def test_invalid_configuration():
    db=Database('sqlite://')
    with pytest.raises(ValueError):
        model_binding(db,BindingItem,'item',column='unknown',current_user=lambda:None,scope=lambda q,u,r:q)
    with pytest.raises(TypeError):
        model_binding(db,BindingItem,'item',current_user=lambda:None,scope=None)
    with pytest.raises(TypeError):enum_binding(int,'category')
