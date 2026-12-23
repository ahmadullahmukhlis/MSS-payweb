import asyncio
import pytest
from pyweb import request_context as c


def test_scope_propagation():
    with c.isolated(request_id="req", payload=[1], secret="token"):
        with c.bind_mapping({"extra": 1}):
            assert c.require_type("extra", int) == 1
            with c.without_keys("secret"):
                assert not c.contains("secret")
            assert c.get("secret") == "token"
        assert not c.contains("extra")
        copied = c.capture_selected("payload")
        copied["payload"].append(2)
        assert c.get("payload") == [1]
        assert c.run_with_context({"request_id":"other"}, c.request_id) == "other"
        async def read():
            await asyncio.sleep(0)
            return c.request_id()
        assert asyncio.run(c.run_with_context_async({"request_id":"async"},read)) == "async"
        assert c.request_id() == "req"
        c.rename_key("payload","data")
        assert not c.contains("payload")
        assert c.context_update("data", lambda x:x+[2]) == [1,2]
        assert c.redacted_logging_fields(["request_id","secret"],redact=["secret"]) == {"request_id":"req","secret":"[REDACTED]"}
        assert c.context_diff({"a":True,"b":1},{"a":1,"c":2}) == {"added":("c",),"removed":("b",),"changed":("a",)}
        with pytest.raises(ValueError):
            c.rename_key("data","secret")
        with pytest.raises(TypeError):
            c.require_type("request_id",int)
        with pytest.raises(RuntimeError):
            def fail():
                raise RuntimeError("error")
            c.run_with_context({"request_id":"failed"},fail)
        assert c.request_id() == "req"
