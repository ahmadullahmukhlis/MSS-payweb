# Add Head-inspired safe document metadata renderer

Create a fresh pyweb.head.Head per request and pass it to a Jinja template. Render with {{ head.render() }} inside the document head. Supports titles, descriptions, canonical links, robots, Open Graph, language alternates and bounded JSON-LD. Absolute HTTP(S) URLs only. Use trusted canonical origins. This is the initial Head equivalent; route defaults, performance hints and Inertia integration are not yet implemented.
