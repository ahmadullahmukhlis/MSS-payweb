from sqlalchemy import create_engine,text
from types import SimpleNamespace
def make_db():
    engine=create_engine('sqlite://')
    with engine.begin() as c:
        c.execute(text('CREATE TABLE parent (id INTEGER PRIMARY KEY)'));c.execute(text('CREATE TABLE child (parent_id INTEGER REFERENCES parent(id) ON DELETE CASCADE)'))
    return SimpleNamespace(engine=engine)
from pyweb.database_foreign_key_action_contract import foreign_key_action_inventory, action_contract, action_inventory_document, action_inventory_from_document, action_policy_violations, require_action_policy, foreign_key_action_batch, foreign_key_action_gate, action_destructive_keys, action_inventory_equal

def test_foreign_key_action_inventory():
    db=make_db();rows={('parent_id',):{'ondelete':'CASCADE','onupdate':'NO ACTION'}}
    assert foreign_key_action_inventory(db,'child')[('parent_id',)]['ondelete']=='CASCADE'


def test_action_contract():
    db=make_db();rows={('parent_id',):{'ondelete':'CASCADE','onupdate':'NO ACTION'}}
    assert action_contract(rows)==rows


def test_action_inventory_document():
    db=make_db();rows={('parent_id',):{'ondelete':'CASCADE','onupdate':'NO ACTION'}}
    assert action_inventory_document(rows)[0]['columns']==['parent_id']


def test_action_inventory_from_document():
    db=make_db();rows={('parent_id',):{'ondelete':'CASCADE','onupdate':'NO ACTION'}}
    assert action_inventory_from_document(action_inventory_document(rows))==rows


def test_action_policy_violations():
    db=make_db();rows={('parent_id',):{'ondelete':'CASCADE','onupdate':'NO ACTION'}}
    assert action_policy_violations(rows,allowed_delete=['RESTRICT'],allowed_update=['NO ACTION'])==( ('parent_id',),)


def test_require_action_policy():
    db=make_db();rows={('parent_id',):{'ondelete':'CASCADE','onupdate':'NO ACTION'}}
    assert require_action_policy(rows,allowed_delete=['CASCADE'],allowed_update=['NO ACTION'])==rows


def test_foreign_key_action_batch():
    db=make_db();rows={('parent_id',):{'ondelete':'CASCADE','onupdate':'NO ACTION'}}
    assert foreign_key_action_batch(db,['child'])['child']==rows


def test_foreign_key_action_gate():
    db=make_db();rows={('parent_id',):{'ondelete':'CASCADE','onupdate':'NO ACTION'}}
    assert foreign_key_action_gate(db,{'child':{('parent_id',):{'ondelete':'CASCADE'}}})()


def test_action_destructive_keys():
    db=make_db();rows={('parent_id',):{'ondelete':'CASCADE','onupdate':'NO ACTION'}}
    assert action_destructive_keys(rows)==(('parent_id',),)


def test_action_inventory_equal():
    db=make_db();rows={('parent_id',):{'ondelete':'CASCADE','onupdate':'NO ACTION'}}
    assert action_inventory_equal(rows,rows)
