from datetime import datetime,timedelta,timezone
from pyweb.cache_lease_ownership import LocalLeaseStore,lease_extend_many,lease_token_inventory

def test_extend_without_shortening():
    now=datetime(2026,1,1,tzinfo=timezone.utc)
    store=LocalLeaseStore()
    rows=store.acquire_many(["a","b"],now,timedelta(seconds=60))
    tokens=lease_token_inventory(rows)
    assert lease_extend_many(store,tokens,now,timedelta(seconds=1))==rows
    assert lease_extend_many(store,{**tokens,"b":"invalid"},now,timedelta(seconds=120)) is None
    updated=lease_extend_many(store,tokens,now,timedelta(seconds=120))
    assert all(v.expires_at==now+timedelta(seconds=120) for v in updated.values())
    assert lease_extend_many(store,tokens,now+timedelta(seconds=120),timedelta(seconds=1)) is None
