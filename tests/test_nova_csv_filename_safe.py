from pyweb.nova_csv_api import attachment_header

def test_filename_cannot_inject_header():
    value=attachment_header('a"\r\n café')
    assert "\r" not in value and "\n" not in value
    assert "%0D%0A" in value and "%C3%A9" in value

def test_ascii_name_keeps_ordinary_filename():
    assert attachment_header("users")=='attachment; filename="users.csv"'
