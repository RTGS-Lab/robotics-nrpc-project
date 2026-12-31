## Data Sources:

The files are in `simulation/data/` (not in git).

### Hennepin County Parcels (`county-parcels.geojson`):
https://gis-hennepin.hub.arcgis.com/datasets/7975aabf6e1e42998a40a4b085ffefdf_1/explore (2023; it contains a sale date from 2026, so it is probably newer)

Map service named in `county-parcels-metadata.html`: https://gis.hennepin.us/arcgis/rest/services/HennepinData/LAND_PROPERTY/MapServer/1

### MLCCS land cover (`mlccs-hennepin.zip`):
Minnesota Land Cover Classification System, Hennepin County; published 2015-09-14, mapped 2001–2007. From the metadata file inside the zip:
- Map service: https://gis.hennepin.us/arcgis/rest/services/HennepinData/ENVIRONMENT/MapServer/1
- Description: http://gis.hennepin.us/OpenData/Metadata/MLCCS.pdf

### Conservation suitability (`suitability-model-results.geojson`):
Hennepin natural-resource prioritization model, per parcel. Used from this local copy; no download link recorded.
