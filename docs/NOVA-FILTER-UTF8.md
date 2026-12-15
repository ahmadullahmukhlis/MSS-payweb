# Validate UTF-8 text filter values before SQL execution

Text equality filters reject lone Unicode surrogates before database execution.
