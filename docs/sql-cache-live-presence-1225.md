# Implement shared cache presence checks without payload decoding

Use a namespace-scoped SQL EXISTS query to check unexpired cache entries, including cached JSON null.
