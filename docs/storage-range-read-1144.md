# Implement bounded local file range reads

Storage.read_range reads up to 16 MiB from an explicit byte offset and returns fewer bytes at end-of-file.
