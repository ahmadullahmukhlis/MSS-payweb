import os
import shutil
import pytest
from pyweb.inertia_ssr import NodeRenderer

pytestmark = pytest.mark.skipif(os.name != "posix" or not shutil.which("node"), reason="POSIX Node.js required")

def test_default_renderer_output(tmp_path):
    script = tmp_path / "render.mjs"
    script.write_text("process.stdout.write('<p>Rendered</p>');")
    assert str(NodeRenderer(script)({})) == "<p>Rendered</p>"

def test_default_renderer_rejects_oversized_output(tmp_path):
    script = tmp_path / "render.mjs"
    script.write_text("process.stdout.write('x'.repeat(1048577));")
    with pytest.raises(ValueError, match="output too large"):
        NodeRenderer(script)({})
