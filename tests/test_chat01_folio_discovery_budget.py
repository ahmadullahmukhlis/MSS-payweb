import pytest
from pyweb.page_routes import discover_pages,page_router
def test_budget(tmp_path):
    for name in ("a","b"):(tmp_path/(name+".html")).write_text("hello")
    with pytest.raises(ValueError):discover_pages(tmp_path,maximum_pages=1)
    with pytest.raises(ValueError):discover_pages(tmp_path,maximum_files=1)
    with pytest.raises(ValueError):page_router(tmp_path,authorize=lambda *a:True,maximum_pages=1)
    assert len(discover_pages(tmp_path,maximum_pages=2))==2
