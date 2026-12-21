from pyweb.inertia_asset_version_manifest import read_version_manifest, manifest_entry, asset_files, missing_asset_files, require_asset_files, asset_file_sizes, asset_integrity, verify_integrity, asset_release_diff, release_preflight

def test_read_version_manifest(tmp_path):
    m={'app':{'file':'assets/app.js'}}
    asset=tmp_path/'assets'/'app.js';asset.parent.mkdir();asset.write_bytes(b'abc')
    p=tmp_path/'manifest.json';p.write_text(__import__('json').dumps(m))
    assert read_version_manifest(p)==m


def test_manifest_entry(tmp_path):
    m={'app':{'file':'assets/app.js'}}
    asset=tmp_path/'assets'/'app.js';asset.parent.mkdir();asset.write_bytes(b'abc')
    p=tmp_path/'manifest.json';p.write_text(__import__('json').dumps(m))
    assert manifest_entry(m,'app')['file']=='assets/app.js'


def test_asset_files(tmp_path):
    m={'app':{'file':'assets/app.js'}}
    asset=tmp_path/'assets'/'app.js';asset.parent.mkdir();asset.write_bytes(b'abc')
    p=tmp_path/'manifest.json';p.write_text(__import__('json').dumps(m))
    assert asset_files(m,tmp_path)['/assets/app.js']==asset


def test_missing_asset_files(tmp_path):
    m={'app':{'file':'assets/app.js'}}
    asset=tmp_path/'assets'/'app.js';asset.parent.mkdir();asset.write_bytes(b'abc')
    p=tmp_path/'manifest.json';p.write_text(__import__('json').dumps(m))
    assert missing_asset_files(m,tmp_path)==()


def test_require_asset_files(tmp_path):
    m={'app':{'file':'assets/app.js'}}
    asset=tmp_path/'assets'/'app.js';asset.parent.mkdir();asset.write_bytes(b'abc')
    p=tmp_path/'manifest.json';p.write_text(__import__('json').dumps(m))
    assert len(require_asset_files(m,tmp_path))==1


def test_asset_file_sizes(tmp_path):
    m={'app':{'file':'assets/app.js'}}
    asset=tmp_path/'assets'/'app.js';asset.parent.mkdir();asset.write_bytes(b'abc')
    p=tmp_path/'manifest.json';p.write_text(__import__('json').dumps(m))
    assert asset_file_sizes(m,tmp_path)=={'/assets/app.js':3}


def test_asset_integrity(tmp_path):
    m={'app':{'file':'assets/app.js'}}
    asset=tmp_path/'assets'/'app.js';asset.parent.mkdir();asset.write_bytes(b'abc')
    p=tmp_path/'manifest.json';p.write_text(__import__('json').dumps(m))
    assert asset_integrity(m,tmp_path)['/assets/app.js']==__import__('hashlib').sha256(b'abc').hexdigest()


def test_verify_integrity(tmp_path):
    m={'app':{'file':'assets/app.js'}}
    asset=tmp_path/'assets'/'app.js';asset.parent.mkdir();asset.write_bytes(b'abc')
    p=tmp_path/'manifest.json';p.write_text(__import__('json').dumps(m))
    assert verify_integrity(m,tmp_path,asset_integrity(m,tmp_path))


def test_asset_release_diff(tmp_path):
    m={'app':{'file':'assets/app.js'}}
    asset=tmp_path/'assets'/'app.js';asset.parent.mkdir();asset.write_bytes(b'abc')
    p=tmp_path/'manifest.json';p.write_text(__import__('json').dumps(m))
    assert asset_release_diff(m,m)['unchanged']==('/assets/app.js',)


def test_release_preflight(tmp_path):
    m={'app':{'file':'assets/app.js'}}
    asset=tmp_path/'assets'/'app.js';asset.parent.mkdir();asset.write_bytes(b'abc')
    p=tmp_path/'manifest.json';p.write_text(__import__('json').dumps(m))
    assert release_preflight(m,tmp_path)['total_bytes']==3
