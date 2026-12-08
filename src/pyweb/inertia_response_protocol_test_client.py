def assert_page(response,*,component,status=200,required_props=()):
    if response.status_code!=status:raise AssertionError("Unexpected page status")
    if response.headers.get("X-Inertia")!="true":raise AssertionError("Missing Inertia response header")
    if "x-inertia" not in {v.strip().lower() for v in response.headers.get("Vary","").split(",")}:raise AssertionError("Missing Vary")
    if "no-store" not in {v.strip().lower() for v in response.headers.get("Cache-Control","").split(",")}:raise AssertionError("Missing no-store")
    page=response.json()
    if not isinstance(page,dict) or page.get("component")!=component or not isinstance(page.get("props"),dict):raise AssertionError("Invalid page envelope")
    if not set(required_props)<=page["props"].keys():raise AssertionError("Missing required props")
    return page
