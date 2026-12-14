import pytest
from fastapi import FastAPI
from pyweb.boost import ProjectContext

def test_explicit_context_only(tmp_path):
    docs = tmp_path / 'docs'
    docs.mkdir()
    (docs / 'API.md').write_text('Public API notes')
    (tmp_path / '.env').write_text('SECRET=do-not-read')
    app = FastAPI()
    @app.get('/public', name='public')
    def public():
        return {}
    @app.get('/private', name='private')
    def private():
        return {}
    result = ProjectContext(tmp_path, packages=['fastapi', 'not-a-real-distribution-123'],
                            documents=['docs/API.md']).snapshot(app, route_names=['public'])
    assert result['packages']['fastapi']
    assert result['packages']['not-a-real-distribution-123'] is None
    assert list(result['routes']) == ['public']
    assert result['documentation'] == {'docs/API.md': 'Public API notes'}
    assert 'do-not-read' not in str(result)

def test_document_escape_and_budget(tmp_path):
    docs = tmp_path / 'docs'
    docs.mkdir()
    outside = tmp_path / 'secret.md'
    outside.write_text('secret')
    (docs / 'link.md').symlink_to(outside)
    (docs / 'large.md').write_text('x' * 32769)
    for path in ('.env', 'docs/../secret.md', 'docs/link.md', 'docs/large.md'):
        with pytest.raises(ValueError):
            ProjectContext(tmp_path, documents=[path]).docs()
