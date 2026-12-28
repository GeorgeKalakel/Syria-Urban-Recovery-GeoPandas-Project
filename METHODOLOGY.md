# Methodology note

## Conceptual framework
The project separates three layers of evidence:

1. **Administrative geography:** governorate polygons provide the reporting units.
2. **Service inventory:** OpenStreetMap features provide a discoverable, openly accessible snapshot of mapped services.
3. **Recovery evidence:** validated damage and population data may be joined later to support an explicitly qualified screening index.

## Indicators
- `facilities_total`: count of mapped public-service features in the governorate.
- `area_km2`: governorate area calculated in EPSG:6933.
- `facilities_per_1000_km2`: mapped facilities divided by governorate area, multiplied by 1,000.
- Optional `damage_ratio`: damaged buildings divided by assessed buildings, from a validated source.
- Optional `facilities_per_100k`: mapped facilities per 100,000 residents.
- Optional `priority_score`: weighted normalized damage ratio and inverse service availability.

## Why not call the default output a reconstruction priority map?
A facility inventory alone cannot measure war damage, structural safety, household needs, property rights or the cost of rebuilding. OSM coverage is known to be incomplete and spatially uneven in Syria. The default map therefore identifies where mapped service information is concentrated and where data gaps may exist; it does not claim to identify the most damaged governorates.

## Validation plan
- Compare a sample of OSM facilities with official or humanitarian datasets.
- Check feature duplicates and geometry validity.
- Record the date of each data download.
- Compare the optional damage data with the source's geographic and temporal coverage.
- Run sensitivity analysis using alternative index weights (e.g. 50/50 and 70/30).
- Present uncertainty and missing data explicitly.
