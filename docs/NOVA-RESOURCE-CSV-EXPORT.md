# Add bounded policy-scoped CSV exports with spreadsheet formula protection

Use export_page with an explicit export permission in addition to the existing list policy and row scope. The output is a single bounded CSV page, not an unbounded dump. Text with spreadsheet formula prefixes is escaped; still treat exported data as sensitive. Do not log or publicly cache exports.
