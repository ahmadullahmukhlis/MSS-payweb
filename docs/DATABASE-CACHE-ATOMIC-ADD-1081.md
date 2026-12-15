# Implement atomic conditional shared database cache insertion

DatabaseCache.add uses a conditional expired-entry update and a unique-key insert, treating competing inserts as unsuccessful. It preserves namespace isolation.
