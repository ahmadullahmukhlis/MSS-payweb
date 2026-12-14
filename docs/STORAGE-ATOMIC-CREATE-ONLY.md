# Atomic create-only local storage

Storage.put, put_stream and copy accept overwrite=False. They write a private temporary file in the destination directory and atomically link the completed file into the requested name. Existing objects are never overwritten in this mode; a collision raises FileExistsError. Failed uploads and collisions remove temporary files. The default overwrite=True preserves existing behavior.

This feature requires a local filesystem supporting hard links, and the storage root must be controlled by the application. It is not an S3 conditional-write guarantee or a crash-durability guarantee for directory metadata. Use create-only writes for immutable artifacts, deduplication keys and concurrent producers.
