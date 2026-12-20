import pytest
from pyweb.notification_coalescing_plan import coalesce_notifications
def test_plan():
    a={"recipient":"u1","topic":"orders"}
    b={"recipient":"u2","topic":"orders"}
    assert coalesce_notifications([])==()
    assert coalesce_notifications([a,b,a])==((("u1","orders"),(0,2)),(("u2","orders"),(1,)))
    assert coalesce_notifications([a,b],key_fields=("topic",))==((("orders",),(0,1)),)
    with pytest.raises(ValueError): coalesce_notifications([a,b],maximum=1)
    with pytest.raises(ValueError): coalesce_notifications([{}])
