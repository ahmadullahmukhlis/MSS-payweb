import pytest
from pyweb.billing_meter_events import summary_coverage

def row(i,a,b,v):
    return {"id":"mtrusg_"+i,"start_time":a,"end_time":b,"aggregated_value":v}
def page(*rows):
    return {"data":list(rows),"next_after":None}

def test_coverage_gaps_and_order():
    result=summary_coverage(page(row("b",40,50,2),row("a",10,20,3)),start=0,end=60)
    assert result=={"observed_total":5,"covered_seconds":20,"missing_seconds":40,
                    "gaps":((0,10),(20,40),(50,60)),"complete_coverage":False}

def test_zero_observed_is_not_missing():
    assert summary_coverage(page(row("a",0,60,0)),start=0,end=60)["complete_coverage"]
    assert summary_coverage(page(),start=0,end=60)["missing_seconds"]==60

@pytest.mark.parametrize("rows",[(row("a",0,40,1),row("b",20,60,2)),
    (row("a",0,20,1),row("a",20,60,2)),(row("a",0,61,1),),(row("a",0,60,True),)])
def test_invalid_inventory(rows):
    with pytest.raises(ValueError):summary_coverage(page(*rows),start=0,end=60)

def test_partial_pagination_rejected():
    with pytest.raises(ValueError):summary_coverage({"data":[row("a",0,60,1)],"next_after":"mtrusg_a"},start=0,end=60)
