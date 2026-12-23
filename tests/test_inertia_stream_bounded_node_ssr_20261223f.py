import pytest
import os,shutil
from markupsafe import Markup
from pyweb import inertia_ssr as m
PAGE={'component':'Home','props':{},'url':'/','version':'v1'}

def test_ssr_timeout():
    with pytest.raises(ValueError):m.ssr_timeout(0)

def test_ssr_command():
    if not shutil.which('node'):pytest.skip('Node missing')
    r=m.NodeRenderer(__file__.replace('.py','.mjs')) if False else None
    with pytest.raises(TypeError):m.ssr_command(r)

def test_ssr_input():
    assert m.ssr_input({'x':1},100)==b'{"x": 1}'

def test_ssr_decode():
    with pytest.raises(ValueError):m.ssr_decode(b'12',1)

def test_ssr_remaining():
    with pytest.raises(TimeoutError):m.ssr_remaining(0)

def test_ssr_stop_process():
    if os.name!='posix':pytest.skip('POSIX required')
    import subprocess,sys
    p=subprocess.Popen([sys.executable,'-c','import time; time.sleep(10)'],start_new_session=True);m.ssr_stop_process(p);assert p.returncode is not None

def test_ssr_read_stdout():
    if os.name!='posix':pytest.skip('POSIX required')
    import subprocess,sys,time
    with subprocess.Popen([sys.executable,'-c','print("abc")'],stdout=subprocess.PIPE) as p:assert m.ssr_read_stdout(p,deadline=time.monotonic()+2,maximum=4)==b'abc\n'

def test_render_node_bounded(tmp_path):
    if os.name!='posix' or not shutil.which('node'):pytest.skip('Node POSIX required')
    script=tmp_path/'render.js';script.write_text('process.stdout.write("<p>ok</p>")');r=m.NodeRenderer(script);assert m.render_node_bounded(r,PAGE)=='<p>ok</p>'
    with pytest.raises(ValueError):m.render_node_bounded(r,PAGE,max_output_bytes=2)

def test_bounded_node_renderer(tmp_path):
    if not shutil.which('node'):pytest.skip('Node missing')
    script=tmp_path/'r.js';script.write_text('');assert callable(m.bounded_node_renderer(script))

def test_render_with_fallback():
    def fail(page):raise TimeoutError()
    assert m.render_with_fallback(fail,PAGE,lambda p:Markup('fallback'))['fallback']
