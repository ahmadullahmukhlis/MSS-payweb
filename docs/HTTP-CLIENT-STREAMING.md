# Bounded service HTTP streaming

Use the existing fluent HTTP client to stream a trusted service GET response without buffering the entire body:

```python
with service.with_token(token).stream('/export', max_bytes=10_000_000) as (response, chunks):
    response.raise_for_status()
    for chunk in chunks:
        sink.write(chunk)
```

The context closes the response on early exit or exception. Redirects and retries are disabled; the injected HTTP client remains caller-owned. Only identity content encoding is accepted. Both declared Content-Length and actual wire bytes are checked; bytes already delivered to the sink cannot be rolled back, so use a temporary file for atomic downloads. This bounds delivered bytes, not the transport's individual buffer allocations. Use the regular client methods for non-streaming requests.
