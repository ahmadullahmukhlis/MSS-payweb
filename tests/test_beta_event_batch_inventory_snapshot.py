from pyweb.services import Events


def test_event_batch_listener_cannot_replace_validated_inventory():
    events=Events()
    items=[["first",1],["second",2]]
    def first(value):
        items[1][:]=["other",99]
        items.clear()
        return value
    events.listen("first",first)
    events.listen("second",lambda value:value*2)
    events.listen("other",lambda value:0)
    assert events.dispatch_many(items)==[[1],[4]]
    assert items==[]
