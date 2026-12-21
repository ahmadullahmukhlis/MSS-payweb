
from pyweb.cli_generated_output import generated_inventory, generated_report, require_generated, generated_sizes, generated_digests, generated_by_suffix, generated_diff, generated_json, show_checked_generated, generated_manifest

def test_generated_inventory(tmp_path):
    (tmp_path/'app.py').write_bytes(b'abc')
    assert generated_inventory(['app.py'],root=tmp_path)==('app.py',)


def test_generated_report(tmp_path):
    (tmp_path/'app.py').write_bytes(b'abc')
    assert generated_report(['app.py'],root=tmp_path)['missing']==()


def test_require_generated(tmp_path):
    (tmp_path/'app.py').write_bytes(b'abc')
    assert require_generated(['app.py'],root=tmp_path)==('app.py',)


def test_generated_sizes(tmp_path):
    (tmp_path/'app.py').write_bytes(b'abc')
    assert generated_sizes(['app.py'],root=tmp_path)=={'app.py':3}


def test_generated_digests(tmp_path):
    (tmp_path/'app.py').write_bytes(b'abc')
    assert generated_digests(['app.py'],root=tmp_path)['app.py']==__import__('hashlib').sha256(b'abc').hexdigest()


def test_generated_by_suffix(tmp_path):
    (tmp_path/'app.py').write_bytes(b'abc')
    assert generated_by_suffix(['app.py'],root=tmp_path)=={'.py':('app.py',)}


def test_generated_diff(tmp_path):
    (tmp_path/'app.py').write_bytes(b'abc')
    assert generated_diff([],['app.py'],root=tmp_path)['added']==('app.py',)


def test_generated_json(tmp_path):
    (tmp_path/'app.py').write_bytes(b'abc')
    assert 'app.py' in generated_json(['app.py'],root=tmp_path)


def test_show_checked_generated(tmp_path):
    (tmp_path/'app.py').write_bytes(b'abc')
    assert show_checked_generated(['app.py'],root=tmp_path,as_json=True,stream=__import__('io').StringIO())==('app.py',)


def test_generated_manifest(tmp_path):
    (tmp_path/'app.py').write_bytes(b'abc')
    assert generated_manifest(['app.py'],root=tmp_path)['app.py']['bytes']==3
