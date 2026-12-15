# Add streaming local storage checksum and bounded reads

Storage.checksum streams SHA-256 computation. get_bounded reads at most the configured byte budget plus one sentinel byte and rejects larger objects, reusing existing root and path validation.
