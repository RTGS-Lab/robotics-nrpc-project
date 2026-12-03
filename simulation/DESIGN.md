# Simulation design: working document

Status: **design discussion in progress; no code written.** Started 2026-12-03.
Keep this file current: when the user decides something, move it from §6 to §2 with the date.

> **Resume here (as of end of session 1, 2026-12-03):** every question is resolved except **Q6–Q13** in §6, under "Original questions not yet answered". The user will answer them in a later session. Next steps:
> 1. Go through Q6–Q13 with the user, asking follow-ups where needed.
> 2. Record the answers in §2.
> 3. Write a concrete architecture and step-by-step build plan (refining §3) for the user to review.
>
> Still no code until the user says the design phase is over.

---

## 1. Purpose

Field data never has ground truth (true invasive presence, true worker reliability). The simulation does. Its main value is letting us generate a known "true" world and known worker error rates, then check whether the estimator recovers them and whether the planner improves the map.

**Focus (decided):** SQ1 and SQ3 from the proposal. SQ2 (harmonizing historical data from different organizations) comes later. The design should allow historical organizations to be added as observers.

### Experiments the simulation should support

| Experiment | Question | Vary | Measure |
|---|---|---|---|
| SQ1: identifiability | Can per-worker (d_i, f_i) be estimated without ground truth? | Survey overlap, number of robot reference visits, spread of worker reliabilities | Error in estimated (d_i, f_i); convergence speed |
| SQ3: planning | Does a reliability-aware planner beat a perfect-detection planner, current practice, or random? | Planner, budget, team mix | Map accuracy vs. truth (Brier, AUC, calibration), remaining uncertainty, cost |
| Calibration weight | How much re-survey effort is worth it? | λ (weight on reliability uncertainty) | As above |
| Robot value | Gain from adding k robots | k, robot sensor quality, escort overhead | Accuracy gain per unit cost |
| Cell size | Effect of belief cell size on SQ1/SQ3 | 10 / 30 / 100 m | As above |
| Misspecification (later) | Fixed-rate estimator vs. truly varying rates | Varying true rates | Estimation error |
| Prior informativeness (later) | Effect of the starting belief | b0 variants | As above |

---

## 2. Decisions made

All decided 2026-12-03 unless noted.

1. **Scope:** SQ1 + SQ3 first.
2. **Observer types:** humans and quadruped robots in v1. UAVs were only an example: don't implement them, but adding UAVs or other observers later must be straightforward.
3. **Spatial units:** two layers. **Parcels** are the units of assignment, cost and access. **Grid cells** hold the belief map. It must be possible to switch to all-parcels or all-cells later.
4. **Candidate parcels:** all parcels in v1. Filters must be easy to add later (e.g. public land only, suitability threshold).
5. **Master parcel set:** `county-parcels.geojson` (the larger file), slimmed down by a one-time preprocessing step (§4).
6. **Suitability file:** Hennepin's natural-resource conservation suitability score per parcel (the county prioritization model). The user confirmed the field meanings in §4. Its main use is **priority** (reward weights). The user said "both" priority and prior, but suitability is **not** correlated with invasive extent or density. See §6 C1 for the proposed handling (pending confirmation).
7. **Teams:** the planner chooses mixes of humans and robots. Fixed crews must remain possible as an alternative.
8. **Replanning:** adaptive, **daily** (plan in the morning, add observations at night).
9. **Team rules: all adjustable parameters.** Defaults:
   - max robots per human = 2
   - total robots ≤ 5 (robots are expensive)
   - a robot surveys on its own but stays near its human (no dropping it in one city and driving to another)
   - teams may split and recombine during the day while staying near each other
   - default radii (confirmed as reasonable): robot within ~500 m of its human; team members within ~1–2 km of each other. Measured as straight-line distance; parcel counts don't work because parcel sizes vary too much.
10. **Worker error rates in v1:** fixed (d_i, f_i) per person, different from person to person, for **both the simulated truth and the estimator**. Later, both must be able to vary (with space, time, density, effort, fatigue…). Proposed design: the sensor model is a function of covariates, and v1 makes it a constant.
11. **Reward:** values **both** priority-weighted map uncertainty **and** uncertainty about worker reliability, so deliberate calibration re-surveys happen: `reward = priority-weighted map uncertainty + λ × reliability uncertainty`, with λ adjustable (sweeping λ is an experiment).
12. **Unscored parcels (A1):** the suitability file is the model the user means. The handling in order of preference:
    1. a `has_score` flag (never silently treat missing as 0)
    2. copy the score from overlapping old parcels in the suitability file, weighted by area
    3. fall back to the average of neighbouring parcels
    4. an optional rule per parcel class

    The user's view: "it doesn't have to be perfect."
13. **Starting belief vs. suitability (C1):** three things kept completely separate.
    - The true map comes from prevalence, habitat covariates and a hidden spatially correlated random field Z. Suitability's coefficient defaults to 0.
    - The starting belief b0 is a flat base-rate prior with a habitat mask, and never sees Z.
    - Priority comes only from suitability.
14. **Land cover:** use the user's **MLCCS** layer (facts in §4) for the habitat mask and habitat covariates. Data lives in `simulation/data/`, which is gitignored (`/simulation/data`).
15. **MLCCS version and class field:** use the **original** official layer (with `.xml` metadata) and its **`C_NUM`** as the land-cover class. The habitat table is keyed on `C_NUM`. The user deleted the analysis version (its `LEVEL_*` fields were of unknown origin). They renamed the original to **`simulation/data/mlccs-hennepin.zip`**, containing `mlccs-hennepin.{shp,shx,dbf,prj,cpg,xml}`. GDAL reads it in place via `/vsizip/` (verified: 46,745 features, EPSG:26915).
16. **Keeping the starting belief honest (L2):** five mechanisms, each an adjustable setting. **On by default:**
    1. the true map uses MLCCS with a random fraction of polygons reclassified, while the starting belief sees the original
    2. the starting belief knows the land-cover classes but **not** the habitat weights, which the estimator learns from surveys

    **Off by default:**
    3. the starting belief sees coarser classes only
    4. the starting belief uses a different source layer (e.g. NLCD)
    5. hidden covariates used only by the true map
17. **Habitat table (L1):** accepted as proposed (table in §6 L1). It must be an **editable configuration file**, not values written into the code, so the user can change the habitat share and weight per `C_NUM` range, the `C_TEXT` keyword modifiers, and later add tables for other species.
18. **Grid cell size:** belief map **30 m** default, ground truth **5–10 m**, both adjustable. Square grid; hexagons (e.g. H3) remain a possible future option. Sweeping 10/30/100 m is an experiment.

---

## 3. Proposed architecture (agreed in outline; details not yet confirmed)

The proposal's ρPOMDP tuple (S, A, Ω, T, O, ρ, b0, C, m) maps onto these components:

1. **World (ground truth, hidden from estimator and planner).** Cells hold true presence (and later density). Generated as `P(presence) = logistic(β0 + β·habitat covariates + Z)`, where Z is a spatially correlated random field (clumping) and β0 sets prevalence. Suitability has its own coefficient, default 0. Ground truth is at a finer resolution than the belief map (proposed 5–10 m). Spread over time and treatment are optional later additions.
2. **Spatial layers.** Assignment units (parcels) and belief units (cells), linked by a precomputed **overlap table** (fraction of each cell in each parcel, by area). All-parcels or all-cells are special cases of the same structure.
3. **Observers.** Built from parts rather than a deep class hierarchy:
   - movement (speed, terrain access, range or battery, needs an escort)
   - sensor model (detection and false-positive rates as a function of covariates; constant in v1; each person has their own hidden true values)
   - cost (wage per hour, setup time)
   - behavior (humans may stray from the plan)

   UAVs and historical organizations (SQ2) are other combinations of these parts.
4. **Observation stream.** Records shaped like the real data: per-cell detections, GPS track, time on task, observer ID. The estimator sees only these, so real field data can go through the same interface later.
5. **Joint estimator.** Belief over cell presence plus a posterior over each observer's (d_i, f_i). Candidate methods: occupancy models, Dawid–Skene-style EM, Bayesian inference. Not yet chosen.
6. **Planner.** Daily: candidate narrowing → team formation (subject to the team rules) → assignment and routing → maximize reward (§2.11). Candidate methods: greedy information gain, team orienteering or vehicle routing as a mixed-integer program, POMCP-style search. Baselines: a perfect-detection planner, "current practice", random.
7. **Candidate pipeline.** A filter chain (empty in v1) followed by a **narrowing** step. Planning over all 445k parcels each day is infeasible: a full travel matrix would have ~2×10¹¹ entries. Narrowing options: top-N by an inexpensive score, or grouping parcels into sites.
8. **Metrics and logging.** Every quantity is scored against the ground truth.

Suggested build order (not yet agreed):
1. Preprocessing on a small sub-area (one city or a few parks).
2. Static world with humans whose error rates are *known*, plus the planner.
3. Unknown error rates and the estimator.
4. Robots as the reference sensor.
5. Scale to the whole county.
6. Later: SQ2, dynamics and treatment, varying error rates, UAVs.

---

## 4. Data facts and preprocessing plan

### county-parcels.geojson (master)
- 448,315 features (448,312 unique `PID`); 3,161 MultiPolygons. CRS84; one feature per line.
- `PARCEL_AREA` is in **ft²**; `ShapeSTArea` is in **m²**. Summing `PARCEL_AREA` gives ~527k acres, more than the county's area. Condo parcels are probably stacked or overlapping, which needs handling in the overlap table.
- Parcel size: median ~11,460 ft² (~0.26 ac), 90th percentile ~2.1 ac, 99th ~16 ac, max ~627 ac.
- `PR_TYP_NM1` is a **tax class, not a land use**: 64% RESIDENTIAL, plus condos and townhouses. Most Three Rivers Park District parcels are typed "VACANT LAND-RESIDENTIAL". Don't use it to find natural areas.
- README says the data is from 2023, but it contains a `SALE_DATE` of 202610, so it's probably newer.

### suitability-model-results.geojson
- 445,517 features, single line, EPSG:4326. Fields (10-character truncated names; meanings confirmed by user): `Spatial_Co` spatial connectivity, `Habitat_Qu` habitat quality, `Size`, `Wildlife_P` wildlife, `Risk_of_Co` risk of conversion, `Water_Res` water resources (all 0–1), `Overall_Va` overall value (0–78, median 13.6, 99th percentile 29.1), `Rank` (1 = best), `PID`.
- Same shapes as the parcels file. It's smaller only because it has 11 attributes instead of ~95 (attributes: 113 MB vs 1.15 GB).
- Top-ranked parcels are federal, state, park-district and city natural areas, plus some large private holdings.
- **Mismatch with the master set:** 3,669 parcel IDs exist only in the parcels file. ~3,537 are private, mostly new subdivisions owned by homebuilders; about half are typed VACANT LAND-RESIDENTIAL and ~7,500 acres in total. 874 IDs exist only in the suitability file, likely the parent parcels before they were split. So the gap is from different data years, not protected status.
- Protected land **is** scored here. Three Rivers: 356/357 scored, median 19.7. School districts: 495/497, median 10.5. Minneapolis park board: 326/328, median 15.8. Federal: 48/48, median 36.8.

### MLCCS land cover (`simulation/data/`)
- **Vector polygons, not a raster, so there is no pixel resolution.** It was mapped from aerial photo interpretation plus field surveys. According to the `.xml` metadata, the **minimum mapping unit is 1 acre for natural vegetation and 2 acres for artificial cover**. 46,745 polygons; NAD83 / UTM 15N (EPSG:26915); ~1,600 km² (the whole county). Mean polygon ~3.4 ha. 4,063 polygons are under 0.5 ac (below the minimum mapping unit, so likely slivers or features surveyed in the field). 1,158 are under 900 m² (one 30 m cell). 4 have empty geometry.
- **Old:** field dates 2001–2007, imagery from 1994–2005. Areas developed since then (e.g. the new subdivisions in §4) aren't reflected. Acceptable for a simulation, where the true map is synthetic anyway.
- **Hierarchy fields:** `LEVEL_1`/`LEVEL_3`/`LEVEL_5` codes, `C_TEXT` description, `M_*` modifier fields, `FLD_DATE`, `IMG_TYPE`, `ACRES`.
- **Do not use `UNIQUE_ID` as a key:** only 4,248 distinct values and 28,660 empty. `GlobalID` is unique within a file but differs between the two versions.
- **`LEVEL_1` area** (from the `LEVEL_1` field in the analysis version):

  | Code | Area | Class (standard MLCCS meaning, to verify) |
  |---|---|---|
  | 10000 | 751 km² | artificial surfaces |
  | 20000 | 318 km² | planted/cultivated |
  | 60000 | 207 km² | herbaceous |
  | 90000 | 143 km² | water |
  | 30000 | 125 km² | forest |
  | 40000 | 44 km² | woodland |
  | 50000 | 12 km² | shrubland |
- **Useful for habitat:**
  - `C_TEXT` includes impervious-cover bands (e.g. "26–50% impervious cover"). These give a fraction of each polygon that can hold habitat.
  - It explicitly marks **"altered/non-native dominated"** forest, woodland, grassland and wetland classes, which are a natural covariate for invasive presence.
- The user's `/home/alec/projects/school/shapefiles/` folder also holds what appear to be the suitability model's other input layers: Protected_Areas, Natural_Spaces, Quality_Community, Wildlife_Action_Network, Risk_of_Development and others. Protected_Areas could later serve as a candidate filter.

#### Comparison of the two MLCCS versions (2026-12-03; the analysis version has since been deleted, kept here for the record)
Polygons were matched on centroid + area, because neither ID field matches across versions.
- **Geometry is identical:** all 46,741 non-empty polygons match one-to-one, with the same vertex counts and area differences under 6×10⁻⁶ m². Same CRS and same extent. The `.shp` files are the same size but differ byte by byte only because the **records are in a different order**.
- **All 62 shared attribute fields have identical values,** except `GlobalID`, which was regenerated.
- **Why the `.dbf` sizes differ (131.6 MB vs 39.8 MB; 2,815 vs 851 bytes per record):** `.dbf` uses fixed-width fields. The analysis version stores every number as `Real(24.15)` and every string as width 80, where the original uses `Integer(1–6)` and `String(2–16)`. It also adds 7 fields.
- **Only in the original:** `OBJECTID`, `ShapeSTAre`, `ShapeSTLen`, and the `.xml` metadata (source: Hennepin GIS ENVIRONMENT MapServer/1; metadata date 2015-09-14).
- **Only in the analysis version:**
  - `LEVEL_1`, `LEVEL_3`, `LEVEL_5` (182 empty)
  - `COMM_ID_NU` (77 values, 38,345 zeros; a community ID?)
  - `SP_LIST` (1,047 non-empty; a species-list code?)
  - `Shape_Len`, `Shape_Area` (equal to `ShapeSTAre`/`ShapeSTLen`)
- **`LEVEL_5` disagrees with `C_NUM` in 1,104 polygons (560 patterns).** Some make a generic class more specific (e.g. `C_NUM` 24000 "cultivated" → 24112). Others change the meaning:
  - 32170 altered/non-native forest → 62140 grassland with sparse trees
  - 13124 ↔ 13134 impervious bands swapped

  Origin unknown, even to the user. Decision §2.15: ignore them and use `C_NUM`.

### Preprocessing plan (proposed)
A one-time streaming conversion to a slim binary file (e.g. GeoParquet) in a projected coordinate system (e.g. UTM 15N or the county's system), about 100 MB. The simulation never reads the GeoJSON while running.
- **Keep:** `PID`, geometry, `PR_TYP_NM1`, `HMSTD_CD1` (homestead flag), `MUNIC_NM`, `WATERSHED_NO`, derived `owner_category`, joined suitability fields, `has_score` flag.
- **Drop:** names and mailing addresses, tax, value, sale and mortgage fields, metes-and-bounds text, lot and block, the repeated `_2`/`_3`/`_4` blocks, `LAT`/`LON`.
- **Derived products:** projected centroids, area (m²), parcel↔cell overlap table, spatial index.

---

## 5. Recommendations made, awaiting explicit confirmation

None at the moment. Cell size was confirmed 2026-12-03 (§2.18). Reasons recorded for reference: phone GPS error under canopy is ~5–15 m; larger cells give more overlap, which helps SQ1; 30 m lines up with 30 m land-cover products; ~1.7M cells county-wide before masking.

---

## 6. Open questions

### Land-cover follow-ups
- **L1. MLCCS → habitat lookup table.** *Decided (2026-12-03), see §2.17:* the values below are accepted as defaults and must live in an editable configuration file.

  The table is configurable and keyed on `C_NUM` code ranges, with `C_TEXT` keyword overrides. Each polygon gets two numbers:
  - **habitat share:** the fraction of the area that can hold plants (1 − impervious fraction, using the band midpoint)
  - **habitat weight** h ∈ [0, 1]: the relative suitability of that share for the species

  In the true-map model, presence logit = β0 + β_h·h + Z.

  The values are for **common buckthorn** (*Rhamnus cathartica*); species is still open, Q9. They are suggestions from general buckthorn ecology (shade-tolerant, invades forest understory and edges, spread by birds, favored by disturbance), **not from a specific source**. Verify them against the proposal's MDA buckthorn reference or the DNR before relying on any result. Glossy buckthorn (*Frangula alnus*) differs mainly in wet habitats: it would be much higher in shrub swamps, fens and wet meadows.

  | `C_NUM` range | Example classes | km² | Share | h (common buckthorn) |
  |---|---|---|---|---|
  | 11000 | deciduous/oak trees with x% impervious | 143 | 1 − imp | 0.6 |
  | 12000 | shrubs/brush with x% impervious | 0.4 | 1 − imp | 0.6 |
  | 13000 | short grasses + mixed trees with x% impervious (residential) | 359 | 1 − imp | 0.35 (yard hedges, fencerows) |
  | 14000 | buildings/pavement | 238 | 1 − imp | 0.1 |
  | 21000–22000 | planted/maintained trees and shrubs | 11 | 1 | 0.5 |
  | 23000 | short grasses (turf, parks, golf) | 143 | 1 | 0.1 (long grasses / sparse trees: 0.25) |
  | 24000 | cultivated crops | 130 | 1 | 0.05 |
  | 31000, 33000 | coniferous / mixed forest, tamarack swamp | 1.3 | 1 | 0.4 |
  | 32000 | deciduous forest (maple-basswood 0.7, oak 0.9, floodplain 0.6) | 131 | 1 | 0.8 |
  | 41000–43000 | woodlands, oak woodland-brushland | 44 | 1 | 0.9 |
  | 51000–52000 | bog, shrub swamp, wet meadow shrub | 12 | 1 | 0.3 |
  | 61000 | grassland / emergent / graminoid | 172 | 1 | upland 0.25; saturated or seasonally flooded 0.1 |
  | 62000 | grassland with sparse trees (savanna-like) | 44 | 1 | 0.7 |
  | 63000–64000 | seepage meadow, aquatic marsh | 4 | 1 | seepage 0.1; aquatic 0 |
  | 8xxxx | shores, mud flats | 0.1 | 1 | 0.05 |
  | 9xxxx | open water | 108 | 0 | 0 |
  | **Modifier** | `C_TEXT` contains "altered/non-native" | | | **+0.15** (cap 1.0) |

  Possible later covariates: distance to forest edge (buckthorn concentrates along edges) and distance to known infestations.
- **L2. Keeping the starting belief honest with land cover.** *Decided (2026-12-03), see §2.16:* options 1 and 2 on by default, the rest available as settings. Options for reference:
  1. **Reclassification ("land changed since 2007"):** the true map uses MLCCS with a random fraction of polygons reclassified; the starting belief sees the original. *Agreed.*
  2. **Unknown habitat weights:** the starting belief knows the land-cover classes but not how they relate to presence. β_h and the per-class h are unknown parameters the estimator learns from surveys, with a weak prior or a deliberately misspecified table. This is the most realistic option, because managers know the land cover but not exact infestation rates.
  3. **Coarser classes for the starting belief:** the true map uses fine classes (`C_NUM`, Level 5) and the belief sees only `LEVEL_1`.
  4. **A different source layer for the starting belief:** e.g. NLCD 30 m, while the true map uses MLCCS. This mirrors real use, where the prior comes from whatever layer is available.
  5. **Hidden covariates in the true map only:** e.g. edge distance or a "disturbance history" field. The hidden random field Z already does this generically.

- **L3. Data location.** *Decided (2026-12-03):* the user copied both MLCCS versions (and moved the GeoJSON files) into `simulation/data/`.
- **L4. Which MLCCS version?** *Decided (2026-12-03), see §2.15:* the original, with `C_NUM` as the class.
- **L5. `.gitignore`.** *Resolved (2026-12-03):* the user replaced the entries with `/simulation/data`. `git check-ignore` confirms all data files are ignored.

### Original questions not yet answered
- **Q6. Cost model.** Does "cost to reach" mean travel only, or also on-site effort and robot setup? Is it money, time or both? Where do teams start each day (one depot, several county facilities, homes)? Road-network or straight-line travel? (Straight-line suggested for v1.)
- **Q7. Objective.** Mostly decided (§2.11). Still open: is **treatment** an action in the simulation, or survey only?
- **Q8. Time horizon.** A single season with daily steps, or several years with spread and management states? How many workdays per season and hours per day?
- **Q9. Species.** One (buckthorn) or several? Model native look-alikes as the cause of false positives?
- **Q10. Ground-truth realism.** Land cover is decided (MLCCS, §2.14). Still open: is there real data (county or partner records, EDDMapS, …) to calibrate prevalence and how clumped patches are?
- **Q11. Robot sensor.** Are its detection rates known exactly, or a tight but uncertain estimate (as in the proposal)? What is its battery or daily operating limit? How long does setup and transport take?
- **Q12. Movement detail.** Do agents follow actual paths inside parcels (partial cell coverage, realistic GPS logs; matters because truth is finer than the belief map)? Or is a visit abstract (hours of effort plus a coverage fraction)?
- **Q13. Tooling and compute.** Python? Laptop or cluster (e.g. MSI)? Same interfaces for real field data later?

---

## 7. Discussion log

- **2026-12-03, session 1:** read proposal; profiled both data files; agreed on scope, spatial units, team rules, error-rate approach, daily replanning, and reward (§2); proposed cell size, preprocessing, architecture; withdrew the suitability-as-prior idea; created this file and `CLAUDE.md`. Later the same day: A1 and C1 decided; MLCCS chosen and profiled; land-cover follow-ups L1–L3 raised. Then: L3 decided (data in `simulation/data/`); compared the two MLCCS versions; proposed the L1 habitat table and L2 options; raised L4 and L5. User rule recorded in `CLAUDE.md`: no `rm` on paths built from variables. Then: L2, L4, L5 decided (§2.14–16). Then: user deleted the analysis MLCCS copy and zipped the original as `mlccs-hennepin.zip`; L1 accepted (editable config) and cell size confirmed (§2.17–18). Still open: Q6–Q13.
