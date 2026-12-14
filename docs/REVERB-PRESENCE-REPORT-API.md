# Expose authenticated channel occupancy and paginated presence reports

Mount reports_router with the same trusted subject resolver and channel policy used by the presence lifecycle. Every page rechecks current authorization. Counts include only live memberships. Do not expose channels whose occupants must remain private.
