# Keep translation comparison catalogs consistent during reload

Capture both immutable catalogs under the existing reentrant lock before comparing placeholders.
