import pytest
from pyweb.migrations import Migrator


def test_invalid_expected_manifest_rejected_before_io():
    class Inspector:
        validate_manifest=Migrator.validate_manifest
        def release_manifest(self,**options):
            pytest.fail("unexpected source inspection")
        def migration_preflight(self,**options):
            pytest.fail("unexpected preflight")
    inspector=Inspector()
    for helper in (Migrator.verify_manifest,Migrator.manifest_release_report):
        for manifest in (None,[],{"invalid":"0"*64},{"0001_test.py":"bad"}):
            with pytest.raises(ValueError,match="Invalid migration manifest"):
                helper(inspector,manifest)
