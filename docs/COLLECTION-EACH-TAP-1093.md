# Implement eager and lazy collection tap and each operations

Collection.tap observes the collection without replacing it; each visits items until a callback returns literal False. LazyCollection.tap_each observes items only when consumed.
