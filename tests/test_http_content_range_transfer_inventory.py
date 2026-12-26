from itertools import repeat
import pytest
from pyweb.http_content_range_contract import ContentRange,range_transfer_plan

def test_gap_planning():
    r=lambda a,b:ContentRange(a,b,10)
    report=range_transfer_plan([r(5,7),r(0,1),r(2,3)],10)
    assert report["covered"]==(r(0,3),r(5,7))
    assert report["missing"]==(r(4,4),r(8,9))
    assert report["received"]==7 and report["remaining"]==3
    assert report["resume_at"]==4 and not report["complete"]
    assert range_transfer_plan([r(0,9)],10)["complete"]
    assert range_transfer_plan([],0)["complete"]
    with pytest.raises(ValueError):range_transfer_plan([r(0,3),r(3,5)],10)
    with pytest.raises(ValueError):range_transfer_plan(repeat(r(0,1)),10,maximum=2)
