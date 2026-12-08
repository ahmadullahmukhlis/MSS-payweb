def assert_component(response,*,status=200,contains=()):
    if response.status_code!=status:raise AssertionError("Unexpected component status")
    if "no-store" not in {v.strip().lower() for v in response.headers.get("Cache-Control","").split(",")}:raise AssertionError("Missing no-store")
    if status!=200:return response
    payload=response.json()
    if not isinstance(payload,dict) or not isinstance(payload.get("html"),str):raise AssertionError("Invalid component envelope")
    if any(fragment not in payload["html"] for fragment in contains):raise AssertionError("Missing expected fragment")
    return payload["html"]
