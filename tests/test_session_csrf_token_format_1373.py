from unittest.mock import MagicMock
from fastapi import HTTPException
from pyweb.security import Sessions,digest
import pytest

def test_csrf_requires_generated_token_format(monkeypatch):
    monkeypatch.setattr("pyweb.security.time.time",lambda:100)
    db=MagicMock()
    row=db.transaction.return_value.__enter__.return_value.get.return_value
    row.expires=200
    row.user_id=7
    row.csrf=digest("b"*43)
    request=MagicMock()
    request.method="POST"
    for value in ("","b"*44,"é"*43,chr(0xd800)):
        request.headers.getlist.side_effect=lambda key: ["pyweb_session="+"a"*43] if key.lower()=="cookie" else [value] if key.lower()=="x-csrf-token" else []
        with pytest.raises(HTTPException) as error:Sessions(db).current(request)
        assert error.value.status_code==403
    request.headers.getlist.side_effect=lambda key: ["pyweb_session="+"a"*43] if key.lower()=="cookie" else ["b"*43] if key.lower()=="x-csrf-token" else []
    assert Sessions(db).current(request)==7
