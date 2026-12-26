from datetime import datetime,timezone,timedelta
import pytest
from pyweb.http_cache_age import corrected_age_refresh_plan

def test_refresh_plan(monkeypatch):
    from pyweb import http_cache_age as age
    now=datetime(2026,1,1,tzinfo=timezone.utc)
    monkeypatch.setattr(age,"corrected_age_deadline",lambda entry:entry)
    monkeypatch.setattr(age,"corrected_age_decision",lambda entry,instant:{"revalidate":entry<=instant,"state":"stale" if entry<=instant else "fresh"})
    rows={"later":now+timedelta(seconds=60),"near":now+timedelta(seconds=2),"old":now-timedelta(seconds=1)}
    result=corrected_age_refresh_plan(rows,now,lead_seconds=5,limit=1)
    assert result["selected"][0]["key"]=="old"
    assert result["due"]==2 and result["deferred"]==1
    with pytest.raises(ValueError):corrected_age_refresh_plan(rows,now,lead_seconds=-1)
