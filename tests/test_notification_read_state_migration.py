from importlib.resources import files
from datetime import datetime,timezone
from sqlalchemy import inspect
from pyweb.database import Database
from pyweb.migrations import Migrator
from pyweb.notification_read_state import InboxReadStore
from pyweb.backend_optional_migrations import install_optional_migrations,ANCHOR

def test_notification_migration_lifecycle(tmp_path):
    root=tmp_path/"project";root.mkdir()
    (root/"main.py").write_text("# generated")
    folder=root/"database/migrations";folder.mkdir(parents=True)
    templates=files("pyweb").joinpath("templates","application","database","migrations")
    (folder/ANCHOR).write_bytes(templates.joinpath(ANCHOR+".tmpl").read_bytes())
    result=install_optional_migrations(root,["notification-inbox"],apply=False)
    name="0020_notification_read_states.py"
    assert result["changed"]==["database/migrations/"+name]
    assert not (folder/name).exists()
    install_optional_migrations(root,["notification-inbox"],apply=True)
    assert not install_optional_migrations(root,["notification-inbox"],apply=True)["changed"]
    isolated=tmp_path/"isolated";isolated.mkdir()
    (isolated/name).write_bytes((folder/name).read_bytes())
    db=Database("sqlite:///"+str(tmp_path/"notifications.db"))
    try:
        runner=Migrator(db,isolated)
        runner.upgrade()
        schema=inspect(db.engine)
        assert schema.has_table("pyweb_notification_read_states")
        assert schema.get_pk_constraint("pyweb_notification_read_states")["constrained_columns"]==["recipient","notification_id"]
        assert any(index["column_names"]==["recipient","read_at","notification_id"] for index in schema.get_indexes("pyweb_notification_read_states"))
        store=InboxReadStore(db);now=datetime.now(timezone.utc)
        store.create("1","message",now);assert store.mark_read("1","message",now)
        assert store.inbox_counts("1")=={"total":1,"read":1,"unread":0}
        runner.rollback()
        assert not inspect(db.engine).has_table("pyweb_notification_read_states")
    finally:db.dispose()
