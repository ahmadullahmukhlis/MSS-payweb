from datetime import datetime,timedelta,timezone
from zoneinfo import ZoneInfo
from pyweb.filesystem_retention_plan import RetentionPolicy,retention_manifest

def test_ambiguous_local_boundary():
    policy=RetentionPolicy(timedelta(hours=1))
    zone=ZoneInfo("America/New_York")
    created=datetime(2026,11,1,0,30,tzinfo=zone)
    first=datetime(2026,11,1,1,30,tzinfo=zone,fold=0)
    second=datetime(2026,11,1,1,30,tzinfo=zone,fold=1)
    assert first.astimezone(timezone.utc)==policy.deadline(created)
    assert policy.eligible(created,first)
    assert policy.eligible(created,second)
    assert policy.eligible(created,first.astimezone(timezone.utc))
    assert not policy.eligible(created,first,protected=True)
    assert retention_manifest(policy,[("file",created,False)],first)[0]["key"]=="file"
