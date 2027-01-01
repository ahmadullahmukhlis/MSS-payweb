from pyweb.distributed import Leases


def test_empty_lease_mutations_do_not_open_database():
    class NoDatabase:
        def transaction(self):
            raise AssertionError("Unexpected transaction")
    leases = Leases(NoDatabase())
    assert leases.release_many({}) == 0
    assert leases.renew_many({}, 60) == {}
