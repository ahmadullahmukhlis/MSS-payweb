
import pytest
from pyweb.message_bag import MessageBag
from pyweb.validation import ValidationError

def test_message_projections():
    b=MessageBag({"z":["required","invalid"],"a":["required"]})
    assert b.last("z")=="invalid"
    assert b.last_messages()=={"z":"invalid","a":"required"}
    assert b.merge_many([MessageBag({"b":["extra"]})]).count()==4
    assert b.field_missing(["z","missing"])==("missing",)
    assert b.sorted_fields().keys()==("a","z")
    yes,no=b.partition_fields(lambda k,v:len(v)>1)
    assert yes.keys()==("z",) and no.keys()==("a",)
    assert b.replace_many({"z":[],"b":["other"]}).keys()==("a","b")
    assert b.field_counts()=={"z":2,"a":1}
    assert b.group_by_message()=={"required":("z","a"),"invalid":("z",)}
    assert MessageBag().require_empty().is_empty()
    with pytest.raises(ValidationError):
        b.require_empty()
