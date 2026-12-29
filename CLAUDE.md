# Robotics NRPC project

Master's thesis (Robotics): **Joint Estimation of Observer Reliability and Invasive Species Distributions for Human–Robot Biomonitoring**. Study area: Hennepin County, MN. The proposal (`reports/proposal/main.tex`, diagram `project-statement-diagram.png`) is expected to change over the coming months.

## Current phase: design reopened (forward, agents-first approach); build not started

We are designing an agent-based simulation in `simulation/` for preliminary testing of the proposal's sub-questions SQ1 (estimating each worker's detection/false-positive rates without ground truth) and SQ3 (adaptive, reliability-aware survey planning), plus the team hypothesis H-T1 (do human-robot teams beat human-only teams at equal cost? H-T1m: because robots scan first?).

**Read `simulation/DESIGN.md` first, starting with its "Resume here" note, then `simulation/SPEC.md`.** On 2026-12-17 the user reopened the design (decisions since then: DESIGN §2.68 onward): the planner also chooses sampling strategies; drones are in v1 with four team conditions compared at equal cost (humans / + drone / + robot dog / + drone + robot dog); surveys only on publicly owned land by default (an editable list, §2.106); pilot area Eden Prairie; hypotheses must state their testability; and the design is rebuilt forwards: agents → objects → read/write (getter/setter) contracts → requirements → diagram → planner and build plan. `SPEC.md` is the draft of that; its §9 marks which steps (D1–D6) are done. **The DESIGN "Resume here" note is the only up-to-date statement of which questions are open and what comes next** (don't copy that here; it goes stale). Ask about two at a time and record each answer in DESIGN §2 before asking the next pair. `simulation/PLAN.md` is on hold (see its §0) until SPEC §9 step D6 re-derives it. DESIGN.md holds every decision made so far, data findings and the history of questions. Update it as decisions are made (move items from "Open questions" to "Decisions", dated).

## Working agreements

- **Do not start a milestone (or write simulation code) until the user says to.** First finish the specification steps D1–D6 (SPEC.md §9), then work through the milestones in PLAN.md in order; each step ends with something the user looks at before the next one starts.
- **Ask, don't assume.** When something is unclear, ask. Proposing a default with reasoning is welcome, but the user confirms it.
- **Flexibility is a standing requirement.** Almost every decision came with "keep it configurable for the future" (observer types, spatial units, candidate filters, team rules, fixed vs. varying error rates, vicinity limits). Prefer parameters and pluggable components over hard-coded choices.
- **Never edit the proposal (`reports/proposal/`); the user does that.** Keep the list of mismatches between proposal and design up to date instead (DESIGN §6, F20). (User instruction, 2026-12-23.)
- **Keep the system diagrams in step.** When `simulation/SPEC.md` §3 (classes) or §7 (diagrams) changes, update the other section, then rebuild the page in the same turn: `python3 simulation/diagrams/build_system.py` (writes `simulation/diagrams/system.html`; never edit that file by hand). The class list comes from SPEC §3 automatically; the four figures and the page text are written in the script, so edit them there if boxes, arrows or wording changed (its header explains how). It stops with an error if a name isn't in §3. Then look at the page. The script only draws the page, so it isn't covered by the "no simulation code" rule. (User instruction, 2026-12-29.)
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
