from sqlalchemy import text
from pyweb.database import Database
from pyweb.database_schema_primary_key_contract import check_primary_keys
def test_keys():
    db=Database("sqlite://")
    with db.engine.begin() as c:c.execute(text("CREATE TABLE memberships (user_id INTEGER, team_id INTEGER, PRIMARY KEY (user_id, team_id))"))
    assert check_primary_keys(db,{"memberships":["user_id","team_id"]})=={}
    assert check_primary_keys(db,{"memberships":["team_id","user_id"]})=={"memberships":{"expected":["team_id","user_id"],"actual":["user_id","team_id"]}}
