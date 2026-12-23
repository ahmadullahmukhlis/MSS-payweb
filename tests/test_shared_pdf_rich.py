import pytest
from pyweb.scaffold import frontend
@pytest.mark.parametrize('kind',['angular','react','vue','svelte','vanilla','next','nuxt'])
def test_pdf_rich_assets(tmp_path,kind):
    frontend(tmp_path,kind)
    p=tmp_path/'frontend/public'
    assert 'recordsPdf' in (p/'mss-pdf.js').read_text()
    assert 'cleanRichText' in (p/'mss-rich.js').read_text()
    assert 'downloadPdf' in (p/'mss-ui.js').read_text()
    assert 'mss-rich-editor' in (p/'mss-workspace.js').read_text()
