import pytest
from pyweb.queue import Queue


def test_conditional_registration_validates_even_existing_handlers():
    queue=Queue(object())
    handler=lambda payload:payload
    queue.register("task",handler)
    for callback,context in ((None,False),(handler,1)):
        with pytest.raises(ValueError,match="Invalid job registration"):
            queue.register_if_missing("task",callback,with_context=context)
    assert queue.register_if_missing("task",lambda payload:None) is False
    assert queue.handlers["task"] is handler
    assert queue.register_if_missing("new",handler,with_context=True)
    assert queue.context_names()==("new",)
