# Template component slots

Components registers application-owned Jinja templates with explicit prop and slot names. Render components with escaped data, named slots and an allowlisted attribute bag. Markup is reserved for reviewed trusted HTML, never user input. Jinja templates are trusted executable configuration, not a sandbox for user-authored templates. This implements an equivalent component primitive rather than PHP Blade syntax compatibility.
