# Image processing

Install a maintained Pillow release. Call convert(raw_bytes, size=(320, 240), mode='cover', format='WEBP'). Contain preserves aspect ratio without upscaling; cover crops to exact size. JPEG transparency is composited on white. Input formats and bytes, decoded pixel count, frame count and output size are restricted; metadata is not copied. For untrusted public uploads, isolate image decoding in a restricted worker and configure request limits and CPU/memory quotas. Animated and vector formats are intentionally unsupported. Tests require Pillow.
