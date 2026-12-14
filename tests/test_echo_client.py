import shutil, subprocess
import pytest
from pyweb.echo_client import install_echo

def test_install_and_browser_protocol(tmp_path):
    target=install_echo(tmp_path)
    with pytest.raises(FileExistsError): install_echo(tmp_path)
    node=shutil.which("node")
    if not node: pytest.skip("Node required for JS protocol tests")
    script=tmp_path/"test.mjs"
    script.write_text("""import assert from 'node:assert/strict';
import {Echo} from './echo.mjs';
const sockets=[], timers=[], received=[];
const echo=new Echo({origin:'https://example.test',socketFactory:url=>{
  const ws={url,close(){}}; sockets.push(ws); return ws;
},schedule:fn=>{timers.push(fn);return timers.length;},cancel:()=>{}});
const sub=echo.channel('orders:1',(payload,id)=>received.push([id,payload]));
assert.match(sockets[0].url,/^wss:\\/\\/example.test/);
sockets[0].onmessage({data:JSON.stringify({events:[{id:1,payload:'x'},{id:1,payload:'x'}]})});
assert.deepEqual(received,[[1,'x']]);
sockets[0].onclose({code:1000}); timers.shift()();
assert.match(sockets[1].url,/after=1$/);
assert.equal(sub.cursor(),1); sub.leave();
assert.equal(echo.channels.size,0);
""")
    subprocess.run([node,str(script)],check=True,timeout=15)
