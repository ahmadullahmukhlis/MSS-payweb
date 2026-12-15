import asyncio
from pyweb.maintenance import Maintenance,MaintenanceMiddleware

def test_head_maintenance_has_no_body(tmp_path):
    m=Maintenance(tmp_path);m.down(30)
    messages=[]
    async def app(*args):raise AssertionError("unexpected downstream call")
    async def send(message):messages.append(message)
    async def receive():return {"type":"http.request","body":b""}
    asyncio.run(MaintenanceMiddleware(app,m)({"type":"http","method":"HEAD"},receive,send))
    assert messages[0]["status"]==503
    assert (b"retry-after",b"30") in messages[0]["headers"]
    assert messages[1]["body"]==b""
