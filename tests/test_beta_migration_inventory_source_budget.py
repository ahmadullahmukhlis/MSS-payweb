import pytest
from pyweb.database import Database
from pyweb.migrations import Migrator


def test_empty_migration_inventory_validates_source_budget(tmp_path):
    db=Database("sqlite://")
    try:
        migrator=Migrator(db,tmp_path)
        for helper in (migrator.migration_source_inventory,migrator.release_manifest):
            for maximum in (0, True, -1, 10485761, None):
                with pytest.raises(ValueError,match="Invalid source budget"):
                    helper(maximum=maximum)
            assert helper(maximum=1)=={}
        (tmp_path/"0001_test.py").write_text("def upgrade(op): pass\ndef downgrade(op): pass\n")
        assert len(migrator.release_manifest())==1
    finally:
        db.dispose()
