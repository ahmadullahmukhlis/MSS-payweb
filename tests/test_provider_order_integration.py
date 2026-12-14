import pytest
from pyweb import Application,ServiceProvider
def test_application_orders_registration_and_boot():
    calls=[]
    class First(ServiceProvider):
        def register(self,c):calls.append("register first");c.instance("first",True)
        def boot(self,a):calls.append("boot first")
    class Second(ServiceProvider):
        requires=(First,)
        def register(self,c):assert c.resolve("first");calls.append("register second")
        def boot(self,a):calls.append("boot second")
    Application(providers=[Second(),First()])
    assert calls==["register first","register second","boot first","boot second"]
    with pytest.raises(ValueError):Application(providers=[Second()])
