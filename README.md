# Syria Urban Recovery Mapping
## A GeoPandas + Python geospatial project

### Project purpose
This project creates a national spatial baseline to support evidence-led urban recovery and reconstruction planning in Syria. It inventories mapped public services (hospitals, clinics, schools, universities and ambulance stations), summarizes their distribution by governorate, and prepares a transparent framework for combining service availability with independently verified building-damage and population data.

**Research question:** How does the mapped distribution of essential public services vary across Syria's governorates, and how can spatial evidence help identify areas that may need further reconstruction assessment?

### Why this matters now
Recent reporting describes reconstruction challenges in damaged Syrian neighborhoods, including Jobar and Al-Haydariya. A December 2026 report also described the proposed Damascus Gateway development covering Jobar, Qaboun, areas east of Bab Sharqi and part of Harasta. These developments underline the need for transparent spatial baselines, reliable infrastructure inventories and attention to residents' access and property rights.

### What this project does
1. Downloads governorate boundaries from geoBoundaries.
2. Queries OpenStreetMap for mapped hospitals, clinics, doctors, schools, universities and ambulance stations.
3. Uses GeoPandas to clean, project, spatially aggregate and summarize the features.
4. Calculates mapped facility density per 1,000 km².
5. Exports GeoPackage layers, CSV indicators and PNG maps.
6. Optionally calculates a screening priority index if the user supplies BOTH a population table and a validated damage-assessment table.

### Important interpretation
The default analysis is a **mapped service-inventory baseline**, not a map of war damage and not a definitive reconstruction ranking. OpenStreetMap is incomplete and unevenly mapped in Syria. A missing facility in OSM does not mean that the facility does not exist. The optional priority score should only be used with documented, comparable, independently verified damage and population data. It is a planning-screening aid, not an engineering safety assessment or a substitute for field verification.

### Installation
Python 3.10 or newer is recommended.

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
python main.py
```

The OSM query may take several minutes and depends on public Overpass API availability. Downloaded governorate-level OSM files are cached in `data/`, so successful queries are reused on later runs.

### Main technologies
- GeoPandas: vector data handling, CRS transformation, spatial aggregation and GIS export.
- OSMnx: retrieval of mapped public-service features from OpenStreetMap.
- Pandas: tabular cleaning and indicator calculation.
- Matplotlib: thematic map production.
- GeoPackage: portable GIS output format.

### Inputs and sources
- **Administrative boundaries:** geoBoundaries, Syria ADM1, open release API: https://www.geoboundaries.org/
- **Mapped facilities:** OpenStreetMap contributors, queried through OSMnx / Overpass: https://www.openstreetmap.org/
- **Context and data-gap warning:** Humanitarian OpenStreetMap Team, ReMapping Syria: https://hotosm.org/en/projects/remapping-syria/
- **Optional population:** WorldPop Syria population estimates: https://hub.worldpop.org/geodata/summary?id=52362
- **Optional damage evidence:** Copernicus Emergency Management Service, EMSN096 Syria damage assessment and reconstruction monitoring: https://mapping.emergency.copernicus.eu/activations/EMSN096/
- **Additional damage evidence (earthquake-specific, not general war damage):** UNOSAT product 3479: https://unosat.org/products/3479

### Optional inputs for a screening priority index
Create these CSV files in `data/`. Governorate names must match the `governorate` values in the boundary output exactly.

`population_by_governorate.csv`
```csv
governorate,population
Damascus,example_value
```

`verified_damage_by_governorate.csv`
```csv
governorate,damaged_buildings,assessed_buildings
Damascus,example_value,example_value
```

Replace the example values with real, cited, comparable data before calculating or presenting a priority score. Do not use the example row as data.

The optional score is:
- 60% normalized verified damage ratio
- 40% normalized inverse mapped-service availability per 100,000 people

Weights are illustrative and should be justified or tested through sensitivity analysis. The result should be described as a screening index, not an official ranking.

### Outputs
After a successful run:
- `outputs/syria_recovery_indicators.gpkg` — governorate and mapped-service layers
- `outputs/governorate_indicators.csv` — tabular indicators
- `outputs/governorate_service_density.png` — choropleth map
- `outputs/mapped_services.png` — mapped service inventory

### Suggested presentation structure
1. Syria's reconstruction challenge and why spatial evidence matters.
2. Research question and objectives.
3. Data sources and limitations.
4. GeoPandas workflow.
5. Indicators and map outputs.
6. How validated damage and population data can extend the analysis.
7. Ethical considerations and recommendations.

### Ethical and methodological safeguards
- Do not infer that an unmapped feature is absent.
- Do not label a building or neighborhood as damaged without verified evidence.
- Do not publish sensitive household-level information.
- Record data dates, licenses, coordinate reference systems and processing steps.
- Validate important findings with local authorities, community organizations and field assessments where safe and feasible.
- Include residents' rights, return, affordability and access to services in reconstruction discussions.
