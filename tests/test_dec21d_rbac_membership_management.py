from pyweb.authorization import Authorization

def test_has_role():
    from pyweb.database import Database
    from pyweb.authorization import Role,Permission,RoleGrant,UserRole,User
    db=Database('sqlite://')
    for m in (User,Role,Permission,RoleGrant,UserRole): m.__table__.create(db.engine)
    a=Authorization(db)
    a.create_role('editor');a.create_role('viewer')
    a.create_permission('read')
    a.grant('editor','read')
    with db.transaction() as s:
        s.add(User(id=1,email='a@example.test',password_hash='test'))
    a.assign(1,'editor')
    assert a.has_role(1,'editor')

def test_has_all_roles():
    from pyweb.database import Database
    from pyweb.authorization import Role,Permission,RoleGrant,UserRole,User
    db=Database('sqlite://')
    for m in (User,Role,Permission,RoleGrant,UserRole): m.__table__.create(db.engine)
    a=Authorization(db)
    a.create_role('editor');a.create_role('viewer')
    a.create_permission('read')
    a.grant('editor','read')
    with db.transaction() as s:
        s.add(User(id=1,email='a@example.test',password_hash='test'))
    a.assign(1,'editor')
    assert a.has_all_roles(1,'editor')

def test_has_any_role():
    from pyweb.database import Database
    from pyweb.authorization import Role,Permission,RoleGrant,UserRole,User
    db=Database('sqlite://')
    for m in (User,Role,Permission,RoleGrant,UserRole): m.__table__.create(db.engine)
    a=Authorization(db)
    a.create_role('editor');a.create_role('viewer')
    a.create_permission('read')
    a.grant('editor','read')
    with db.transaction() as s:
        s.add(User(id=1,email='a@example.test',password_hash='test'))
    a.assign(1,'editor')
    assert a.has_any_role(1,'editor','viewer')

def test_assign_many():
    from pyweb.database import Database
    from pyweb.authorization import Role,Permission,RoleGrant,UserRole,User
    db=Database('sqlite://')
    for m in (User,Role,Permission,RoleGrant,UserRole): m.__table__.create(db.engine)
    a=Authorization(db)
    a.create_role('editor');a.create_role('viewer')
    a.create_permission('read')
    a.grant('editor','read')
    with db.transaction() as s:
        s.add(User(id=1,email='a@example.test',password_hash='test'))
    a.assign(1,'editor')
    assert a.assign_many(1,['viewer'])==1 and a.has_role(1,'viewer')

def test_unassign_many():
    from pyweb.database import Database
    from pyweb.authorization import Role,Permission,RoleGrant,UserRole,User
    db=Database('sqlite://')
    for m in (User,Role,Permission,RoleGrant,UserRole): m.__table__.create(db.engine)
    a=Authorization(db)
    a.create_role('editor');a.create_role('viewer')
    a.create_permission('read')
    a.grant('editor','read')
    with db.transaction() as s:
        s.add(User(id=1,email='a@example.test',password_hash='test'))
    a.assign(1,'editor')
    assert a.unassign_many(1,['editor'])==1

def test_role_user_ids():
    from pyweb.database import Database
    from pyweb.authorization import Role,Permission,RoleGrant,UserRole,User
    db=Database('sqlite://')
    for m in (User,Role,Permission,RoleGrant,UserRole): m.__table__.create(db.engine)
    a=Authorization(db)
    a.create_role('editor');a.create_role('viewer')
    a.create_permission('read')
    a.grant('editor','read')
    with db.transaction() as s:
        s.add(User(id=1,email='a@example.test',password_hash='test'))
    a.assign(1,'editor')
    assert a.role_user_ids('editor')==(1,)

def test_role_user_count():
    from pyweb.database import Database
    from pyweb.authorization import Role,Permission,RoleGrant,UserRole,User
    db=Database('sqlite://')
    for m in (User,Role,Permission,RoleGrant,UserRole): m.__table__.create(db.engine)
    a=Authorization(db)
    a.create_role('editor');a.create_role('viewer')
    a.create_permission('read')
    a.grant('editor','read')
    with db.transaction() as s:
        s.add(User(id=1,email='a@example.test',password_hash='test'))
    a.assign(1,'editor')
    assert a.role_user_count('editor')==1

def test_permission_user_count():
    from pyweb.database import Database
    from pyweb.authorization import Role,Permission,RoleGrant,UserRole,User
    db=Database('sqlite://')
    for m in (User,Role,Permission,RoleGrant,UserRole): m.__table__.create(db.engine)
    a=Authorization(db)
    a.create_role('editor');a.create_role('viewer')
    a.create_permission('read')
    a.grant('editor','read')
    with db.transaction() as s:
        s.add(User(id=1,email='a@example.test',password_hash='test'))
    a.assign(1,'editor')
    assert a.permission_user_count('read')==1

def test_missing_permissions():
    from pyweb.database import Database
    from pyweb.authorization import Role,Permission,RoleGrant,UserRole,User
    db=Database('sqlite://')
    for m in (User,Role,Permission,RoleGrant,UserRole): m.__table__.create(db.engine)
    a=Authorization(db)
    a.create_role('editor');a.create_role('viewer')
    a.create_permission('read')
    a.grant('editor','read')
    with db.transaction() as s:
        s.add(User(id=1,email='a@example.test',password_hash='test'))
    a.assign(1,'editor')
    assert a.missing_permissions(1,'read','write')==('write',)

def test_revoke_all_roles():
    from pyweb.database import Database
    from pyweb.authorization import Role,Permission,RoleGrant,UserRole,User
    db=Database('sqlite://')
    for m in (User,Role,Permission,RoleGrant,UserRole): m.__table__.create(db.engine)
    a=Authorization(db)
    a.create_role('editor');a.create_role('viewer')
    a.create_permission('read')
    a.grant('editor','read')
    with db.transaction() as s:
        s.add(User(id=1,email='a@example.test',password_hash='test'))
    a.assign(1,'editor')
    assert a.revoke_all_roles(1)==1 and not a.roles(1)
