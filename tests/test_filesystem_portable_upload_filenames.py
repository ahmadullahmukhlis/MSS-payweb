import pytest
from pyweb.filesystem_upload_name_policy import upload_portable_name,upload_portable_inventory

@pytest.mark.parametrize("name",["CON.txt","nul.pdf","COM1.log","LPT².txt","report.","a?.txt","AUX .txt"])
def test_nonportable(name):
    with pytest.raises(ValueError):upload_portable_name(name)

def test_valid_and_collisions():
    assert upload_portable_name("report.pdf",extensions=[".pdf"])=="report.pdf"
    with pytest.raises(ValueError):upload_portable_inventory(["Report.pdf","report.pdf"],case_sensitive=True)
    assert upload_portable_inventory(["a.pdf","b.pdf"])==("a.pdf","b.pdf")
