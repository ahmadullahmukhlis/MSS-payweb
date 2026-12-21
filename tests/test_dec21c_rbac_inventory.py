from pyweb.authorization import Authorization
from pyweb.database import Database
from pyweb.authorization import Role, Permission, RoleGrant

def test_role_exists():
    db=Database('sqlite://')
    for model in (Role,Permission,RoleGrant):
        model.__table__.create(db.engine)
    auth=Authorization(db)
    auth.create_role('editor')
    auth.create_role('viewer')
    auth.create_permission('read')
    auth.create_permission('write')
    auth.grant('editor','read')
    auth.grant('editor','write')
    auth.grant('viewer','read')
    assert auth.role_exists('editor')

def test_permission_exists():
    db=Database('sqlite://')
    for model in (Role,Permission,RoleGrant):
        model.__table__.create(db.engine)
    auth=Authorization(db)
    auth.create_role('editor')
    auth.create_role('viewer')
    auth.create_permission('read')
    auth.create_permission('write')
    auth.grant('editor','read')
    auth.grant('editor','write')
    auth.grant('viewer','read')
    assert auth.permission_exists('read')

def test_role_names():
    db=Database('sqlite://')
    for model in (Role,Permission,RoleGrant):
        model.__table__.create(db.engine)
    auth=Authorization(db)
    auth.create_role('editor')
    auth.create_role('viewer')
    auth.create_permission('read')
    auth.create_permission('write')
    auth.grant('editor','read')
    auth.grant('editor','write')
    auth.grant('viewer','read')
    assert auth.role_names()==('editor','viewer')

def test_permission_names():
    db=Database('sqlite://')
    for model in (Role,Permission,RoleGrant):
        model.__table__.create(db.engine)
    auth=Authorization(db)
    auth.create_role('editor')
    auth.create_role('viewer')
    auth.create_permission('read')
    auth.create_permission('write')
    auth.grant('editor','read')
    auth.grant('editor','write')
    auth.grant('viewer','read')
    assert auth.permission_names()==('read','write')

def test_role_permissions():
    db=Database('sqlite://')
    for model in (Role,Permission,RoleGrant):
        model.__table__.create(db.engine)
    auth=Authorization(db)
    auth.create_role('editor')
    auth.create_role('viewer')
    auth.create_permission('read')
    auth.create_permission('write')
    auth.grant('editor','read')
    auth.grant('editor','write')
    auth.grant('viewer','read')
    assert auth.role_permissions('editor')==('read','write')

def test_permission_roles():
    db=Database('sqlite://')
    for model in (Role,Permission,RoleGrant):
        model.__table__.create(db.engine)
    auth=Authorization(db)
    auth.create_role('editor')
    auth.create_role('viewer')
    auth.create_permission('read')
    auth.create_permission('write')
    auth.grant('editor','read')
    auth.grant('editor','write')
    auth.grant('viewer','read')
    assert auth.permission_roles('read')==('editor','viewer')

def test_role_has_permission():
    db=Database('sqlite://')
    for model in (Role,Permission,RoleGrant):
        model.__table__.create(db.engine)
    auth=Authorization(db)
    auth.create_role('editor')
    auth.create_role('viewer')
    auth.create_permission('read')
    auth.create_permission('write')
    auth.grant('editor','read')
    auth.grant('editor','write')
    auth.grant('viewer','read')
    assert auth.role_has_permission('editor','write')

def test_grant_many():
    db=Database('sqlite://')
    for model in (Role,Permission,RoleGrant):
        model.__table__.create(db.engine)
    auth=Authorization(db)
    auth.create_role('editor')
    auth.create_role('viewer')
    auth.create_permission('read')
    auth.create_permission('write')
    auth.grant('editor','read')
    auth.grant('editor','write')
    auth.grant('viewer','read')
    assert auth.grant_many('viewer',['write'])==1 and auth.role_has_permission('viewer','write')

def test_revoke_many():
    db=Database('sqlite://')
    for model in (Role,Permission,RoleGrant):
        model.__table__.create(db.engine)
    auth=Authorization(db)
    auth.create_role('editor')
    auth.create_role('viewer')
    auth.create_permission('read')
    auth.create_permission('write')
    auth.grant('editor','read')
    auth.grant('editor','write')
    auth.grant('viewer','read')
    assert auth.revoke_many('editor',['read','write'])==2 and auth.role_permissions('editor')==()

def test_role_catalog():
    db=Database('sqlite://')
    for model in (Role,Permission,RoleGrant):
        model.__table__.create(db.engine)
    auth=Authorization(db)
    auth.create_role('editor')
    auth.create_role('viewer')
    auth.create_permission('read')
    auth.create_permission('write')
    auth.grant('editor','read')
    auth.grant('editor','write')
    auth.grant('viewer','read')
    assert auth.role_catalog()=={'editor':('read','write'),'viewer':('read',)}
