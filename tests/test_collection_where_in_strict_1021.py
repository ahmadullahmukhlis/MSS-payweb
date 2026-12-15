from pyweb.collections import collect

def test_strict_membership_excludes_missing_fields():
    c=collect([{"v":True},{"v":1},{"v":None},{}])
    assert c.where_in("v",[1]).all()==[{"v":1}]
    assert c.where_in("v",[None]).all()==[{"v":None}]
    assert c.where_not_in("v",[1]).all()==[{"v":True},{"v":None}]
    assert c.where_in("v",[]).all()==[]
