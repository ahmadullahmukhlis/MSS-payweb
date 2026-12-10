from pyweb.database import Database
from pyweb.database_server_version_diagnostics import server_version
def test_version():
    result=server_version(Database("sqlite://"))
    assert result["dialect"]=="sqlite"
    assert isinstance(result["version"],list)
    assert "url" not in result
