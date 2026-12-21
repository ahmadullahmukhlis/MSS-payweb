from pyweb import release_changelog_version_gate as m
import pytest
raw='## [1.1] - 2026-01-01\n- New feature\n\n## [1.0]\n* Initial release\n'

def test_read_changelog():
    assert _read()==raw

def test_release_sections():
    assert list(m.release_sections(raw))==['1.1','1.0']

def test_release_versions():
    assert m.release_versions(raw)==('1.1','1.0')

def test_release_notes():
    assert m.release_notes(raw,'1.0')=='* Initial release'

def test_release_bullets():
    assert m.release_bullets(raw,'1.1')==('New feature',)

def test_release_note_count():
    assert m.release_note_count(raw,'1.0')==1

def test_release_heading_latest():
    assert m.release_heading_latest(raw)=='1.1'

def test_release_require_notes():
    assert m.release_require_notes(raw,'1.0')==('Initial release',)

def test_release_changes():
    assert m.release_changes(raw,raw.replace('New feature','Fix'))['changed']==('1.1',)

def test_release_gate_report():
    assert _gate()['notes']==1

def _read():
    from tempfile import TemporaryDirectory
    from pathlib import Path
    with TemporaryDirectory() as d:
        p=Path(d)/'CHANGELOG.md';p.write_text(raw)
        return m.read_changelog(p)
def _gate():
    from tempfile import TemporaryDirectory
    from pathlib import Path
    with TemporaryDirectory() as d:
        p=Path(d)/'CHANGELOG.md';p.write_text(raw)
        return m.release_gate_report(p,'1.1')
