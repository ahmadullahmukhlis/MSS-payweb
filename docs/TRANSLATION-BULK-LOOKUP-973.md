# Add ordered bulk translation resolution

Translator.get_many resolves up to 256 distinct keys using existing locale fallback and parameter substitution, preserving requested order.
