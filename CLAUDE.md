# Robotics NRPC project

Master's thesis (Robotics): **Joint Estimation of Observer Reliability and Invasive Species Distributions for Human–Robot Biomonitoring**. Study area: Hennepin County, MN. The proposal (`reports/proposal/main.tex`, diagram `project-statement-diagram.png`) is expected to change over the coming months.

## Current phase: design finished, build not started

We are designing an agent-based simulation in `simulation/` for preliminary testing of the proposal's sub-questions SQ1 (estimating each worker's detection/false-positive rates without ground truth) and SQ3 (adaptive, reliability-aware survey planning).

**Read `simulation/DESIGN.md` before continuing,** starting with its "Resume here" note. The user ended the design phase on 2026-12-06 ("for now": it may be revisited). Every question is answered, including the review of `simulation/PLAN.md` (architecture + build plan, P1–P16), which is the plan to build from. On 2026-12-10 the user added a look-ahead ρPOMDP planner and a seasonal-detectability setting to v1 (new M9; DESIGN §2.60–67); P17–P18 are decided and nothing is open. The next step is milestone M0, **but only when the user says to start**. DESIGN.md holds every decision made so far, data findings and the history of questions. Update it as decisions are made (move items from "Open questions" to "Decisions", dated).

## Working agreements

- **Do not start a milestone (or write simulation code) until the user says to.** Work through the milestones in PLAN.md §5 in order; each ends with something the user looks at before the next one starts.
- **Ask, don't assume.** When something is unclear, ask. Proposing a default with reasoning is welcome, but the user confirms it.
- **Flexibility is a standing requirement.** Almost every decision came with "keep it configurable for the future" (observer types, spatial units, candidate filters, team rules, fixed vs. varying error rates, vicinity limits). Prefer parameters and pluggable components over hard-coded choices.
- Commit or push only when asked.
- **Never run `rm` (or any other destructive command) on a path built from a variable.** Use literal paths. Better still, write to new filenames so nothing needs deleting. **If unsure about anything, don't run it; ask.** (User instruction, 2026-12-03.)
- Before warning about repository state (e.g. `.gitignore`), re-read the current file. The snapshot from the start of a session goes stale.

## Data files (`simulation/data/`, gitignored): large, never load whole

| File | Size | Notes |
|---|---|---|
| `county-parcels.geojson` | 1.4 GB | **Master parcel set.** 448,315 features, one per line, CRS84 lon/lat. ~95 attributes; 82% of the bytes are attributes. |
| `suitability-model-results.geojson` | 352 MB | Hennepin natural-resource conservation suitability (prioritization model) per parcel; joins on `PID`. Single line. |
| `county-parcels-metadata.html` | 118 KB | Field definitions for the parcels file. |
| `mlccs-hennepin.zip` | 41 MB zipped (107 MB unzipped) | Official Hennepin MLCCS land cover (`.shp/.shx/.dbf/.prj/.cpg/.xml`); class field = `C_NUM`. Vector polygons, EPSG:26915, mapped 2001–2007. Read in place: `ogrinfo /vsizip/<abs path>/mlccs-hennepin.zip/mlccs-hennepin.shp`. (An "ANALYSIS" copy with extra `LEVEL_*` fields was compared and deleted; see `DESIGN.md` §4.) |
| `../README.md` | | Data source links. |

- Inspect GeoJSON with streaming tools (`grep -o`, `head -c`, `tail -c`); never `json.load` it. Inspect shapefiles with `ogrinfo`/`ogr2ogr` (GDAL is installed; `-dialect SQLite` supports `ST_*` functions).
- **Privacy:** the parcels file contains owner and taxpayer names and mailing addresses. Drop them at preprocessing. Keep only a derived owner category (federal/state/county/city/park district/private…). Never put names in outputs or external requests.
- More data facts (units, parcels that appear in only one file, field meanings) are in `simulation/DESIGN.md` §4.
