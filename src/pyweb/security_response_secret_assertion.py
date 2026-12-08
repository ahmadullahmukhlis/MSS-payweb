def assert_no_secrets(response,secrets):
    body=response.content
    for secret in secrets:
        if not isinstance(secret,str) or not secret:raise ValueError("Nonempty synthetic secret required")
        if secret.encode() in body or any(secret in v for v in response.headers.values()):raise AssertionError("Synthetic secret exposed")
    return response
