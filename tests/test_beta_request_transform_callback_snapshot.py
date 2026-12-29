from pyweb.request_input import RequestInput


def test_transform_fields_snapshots_callback_inventory():
    request=RequestInput({"first":"ada","last":"lovelace"})
    callbacks={}
    def transform_first(value):
        callbacks.clear()
        return value.title()
    callbacks.update({"first":transform_first,"last":str.title})
    transformed=request.transform_fields(callbacks)
    assert transformed.all()=={"first":"Ada","last":"Lovelace"}
    assert request.all()=={"first":"ada","last":"lovelace"}
    assert callbacks=={}
