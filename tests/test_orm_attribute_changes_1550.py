from pyweb.orm_attribute_changes import AttributeChanges
def test_changes():
    c=AttributeChanges({"a":1,"b":[2]})
    assert c.dirty({"a":1,"b":[2]})=={}
    assert c.dirty({"a":2})=={"a":2}
    assert c.removed({"a":2})==("b",)
    assert c.changed({"a":1})
    c.sync({"a":3})
    assert not c.changed({"a":3})
