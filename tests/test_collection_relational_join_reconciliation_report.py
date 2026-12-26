import pytest
from pyweb.collection_relational_join import relational_reconciliation

def test_composite_reconciliation():
    a=[{"tenant":1,"sku":"a"},{"tenant":2,"sku":"a"},{"tenant":1,"sku":None}]
    b=[{"account":1,"code":"a"},{"account":3,"code":"b"},{"account":1,"code":None}]
    options={"left_keys":["tenant","sku"],"right_keys":["account","code"]}
    result=relational_reconciliation(a,b,**options)
    assert result["matched"]==[(a[0],b[0])]
    assert result["left_only"]==a[1:] and result["right_only"]==b[1:]
    assert result["matched_count"]==1 and not result["complete"]
    assert relational_reconciliation(a,b,nulls_match=True,**options)["matched_count"]==2
    assert relational_reconciliation([],[],**options)["complete"]
    with pytest.raises(ValueError):relational_reconciliation(a,b,max_output=1,**options)
