from datetime import datetime,timedelta
from zoneinfo import ZoneInfo
from pyweb.http_deprecation_metadata import lifecycle_state,seconds_until_sunset,lifecycle_document,lifecycle_retirement_plan

def test_repeated_hour():
    zone=ZoneInfo("America/New_York")
    start=datetime(2026,11,1,0,30,tzinfo=zone)
    now=datetime(2026,11,1,1,45,tzinfo=zone,fold=0)
    sunset=datetime(2026,11,1,1,30,tzinfo=zone,fold=1)
    assert lifecycle_state(now,start,sunset)=="deprecated"
    assert seconds_until_sunset(now,sunset)==2700
    assert "v1" in lifecycle_retirement_plan({"v1":lifecycle_document(start,sunset)},now,within=timedelta(minutes=45))
    assert lifecycle_state(sunset,start,sunset)=="sunset"
