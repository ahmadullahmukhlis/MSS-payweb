from pyweb.database import Database
from pyweb.database_transaction_readiness_roundtrip import transaction_ready
def test_ready():
    assert transaction_ready(Database("sqlite://"))
    class Broken:
        def transaction(self):raise RuntimeError("private")
    assert not transaction_ready(Broken())
