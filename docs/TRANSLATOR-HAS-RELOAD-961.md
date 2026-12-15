# Add translation existence checks and targeted catalog invalidation

Translator.has distinguishes a missing key from a translation equal to its key; forget invalidates one normalized locale without clearing the whole catalog cache.
