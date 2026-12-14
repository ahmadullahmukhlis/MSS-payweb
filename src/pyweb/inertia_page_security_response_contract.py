def assert_private_page(response):
    directives={x.strip().lower() for x in response.headers.get("cache-control","").split(",")}
    if "no-store" not in directives:raise AssertionError("Inertia response must not be stored")
    if response.headers.get("x-content-type-options","").lower()!="nosniff":raise AssertionError("Missing nosniff")
    vary={x.strip().lower() for x in response.headers.get("vary","").split(",")}
    if "x-inertia" not in vary and "*" not in vary:raise AssertionError("Missing Inertia Vary")
    return response
