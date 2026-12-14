import shutil,subprocess
import pytest
from pyweb.echo_client import install_echo

def test_redis_delivery_and_gap_notification(tmp_path):
    install_echo(tmp_path)
    node=shutil.which("node")
    if not node:pytest.skip("Node required")
    script=tmp_path/"redis.mjs"
    script.write_text("""import assert from 'node:assert/strict';
import {Echo} from './echo.mjs';
const sockets=[],timers=[],seen=[];let gaps=0;
const echo=new Echo({origin:'https://example.test',socketFactory:url=>{
const socket={url,close(){}};sockets.push(socket);return socket;
},schedule:fn=>{timers.push(fn);return 1;},cancel:()=>{}});
const sub=echo.channel('orders',payload=>seen.push(payload),{transport:'redis',onGap:()=>gaps++});
assert.equal(sockets[0].url,'wss://example.test/broadcast/redis/orders');
const event=JSON.stringify({id:'a'.repeat(32),payload:'new'});
sockets[0].onmessage({data:event});sockets[0].onmessage({data:event});
assert.deepEqual(seen,['new']);assert.equal(sub.cursor(),null);
sockets[0].onclose({code:1000});assert.equal(gaps,1);timers.shift()();
sockets[1].onmessage({data:event});assert.deepEqual(seen,['new']);sub.leave();
assert.throws(()=>echo.channel('bad',()=>{},{transport:'redis',after:2}));
""")
    subprocess.run([node,str(script)],check=True,timeout=15)
