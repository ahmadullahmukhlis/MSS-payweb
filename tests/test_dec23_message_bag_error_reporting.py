import pytest
from pyweb.message_bag import MessageBag

def test_message_reporting():
    bag=MessageBag({"profile.name":["required","short"],"email":["invalid"]})
    assert bag.last("profile.name")=="short"
    assert bag.last_messages()=={"profile.name":"short","email":"invalid"}
    assert bag.counts()=={"profile.name":2,"email":1}
    assert bag.has_message("email","invalid")
    assert bag.replace_field("email",["required"]).get("email")==("required",)
    assert bag.remove_message("profile.name","short").get("profile.name")==("required",)
    merged=bag.merge_many([MessageBag({"email":["taken"]}),MessageBag({"age":["invalid"]})])
    assert merged.get("email")==("invalid","taken")
    assert bag.sorted_fields().keys()==("email","profile.name")
    assert bag.field_prefix_report("profile")=={"fields":("profile.name",),"count":2,"messages":{"profile.name":["required","short"]}}
    assert bag.redacted(["email"]).get("email")==("Invalid value.",)
    assert bag.get("email")==("invalid",)
    with pytest.raises(ValueError): bag.merge_many([bag,bag],maximum=1)
