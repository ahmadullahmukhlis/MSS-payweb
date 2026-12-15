# Implement bounded UTF-8 HTTP response decoding

ServiceHttp.get_text uses the existing successful-download wire-byte budget and decodes strictly as UTF-8, irrespective of server charset declarations.
