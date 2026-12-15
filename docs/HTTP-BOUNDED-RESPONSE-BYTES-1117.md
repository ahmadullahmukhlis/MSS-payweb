# Implement bounded successful HTTP response downloads

ServiceHttp.get_bytes uses the existing bounded identity-encoded streaming API, raises on unsuccessful HTTP responses and closes the response after reading.
