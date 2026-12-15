# Return bodyless maintenance responses for HEAD requests

HEAD maintenance requests return status 503 and Retry-After without a response body, including at the ASGI boundary.
