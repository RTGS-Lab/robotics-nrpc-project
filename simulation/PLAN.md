# Simulation architecture and build plan (draft for review)

Status: **draft, 2026-12-04, waiting for the user's review.** It refines `DESIGN.md` §3 using every decision in `DESIGN.md` §2 (cited as §2.N). Anything here that isn't in §2 is a **proposal**, and the questions for the user are collected in §7 (P1–P12). No code until the user ends the design phase.

---

## 1. The daily loop

```
once:     preprocess data  →  derived files (parcels, land cover, grid, overlap table, road graph)
per run:  generate true world from a seed (buckthorn patches, reclassified land cover)
per workday (~167, April–November):
  1. planner    belief + observer posteriors + resources  →  daily plan
                 (who works, teams, parcels, order, time per parcel)
  2. field      teams travel, walk paths, detect  →  observation records
  3. estimator  all records so far  →  updated belief map + observer posteriors
  4. metrics    compare belief and estimates with the truth, then log
```

**Information boundary.** Only the **world**, **field** and **metrics** components see the truth. The planner and estimator see only:
- observation records;
- public layers (parcels, the original MLCCS, suitability);
- settings, including the known robot operating parameters (§2.29).

A test enforces this: planner and estimator code may not import the truth modules. This is also what makes the switch to real field data possible: real records replace step 2, and steps 1 and 3 stay unchanged (§2.26).

---

## 2. Folder layout

```
simulation/
  DESIGN.md, PLAN.md, README.md
  pyproject.toml          dependencies and package settings
  config/                 every adjustable value, as YAML (editable; nothing hard-coded)
    default.yaml          run settings; points to the files below
    habitat/buckthorn.yaml, habitat/lookalikes.yaml       (§2.17, §2.34)
    observers.yaml        human and robot types: movement, sensor, cost, behavior
    organizations.yaml    organizations, depots, budgets, workers; robot pool
    calendar.yaml         season dates, workdays, holidays, hours per day
    experiments/*.yaml    parameter sweeps
  src/nrpc_sim/           the package (modules in §3)
  tests/
  data/                   gitignored: raw inputs + data/derived/ from preprocessing
  runs/                   outputs, one folder per run (proposed gitignored, P12)
```

---

## 3. Components

### 3.1 `prep`: one-time preprocessing
Every step takes an optional **clip area**, so the whole pipeline can run on a pilot area first (P2). Outputs are GeoParquet in **EPSG:26915** (UTM 15N, metres; same as MLCCS).

| Output | How |
|---|---|
| `parcels.parquet` | Stream the 1.4 GB GeoJSON with GDAL, keeping only the fields in DESIGN.md §4. Never load it whole. Derive `owner_category` from owner names with keyword rules (rules in config), then drop the names. Join suitability on `PID`, set `has_score`, fill gaps per §2.12. |
| access units | Parcels with identical geometry (stacked condos) are merged into one **access unit** listing their PIDs. That avoids double-counting area (P11). |
| `landcover.parquet` | MLCCS polygons with `C_NUM`, `C_TEXT`. Habitat share and weight are **not** baked in: they are computed at run time from the editable habitat table. |
| `grid.parquet` | 30 m belief cells (size is a setting) over the county, with land-cover class fractions per cell. |
| `overlap.parquet` | Parcel ↔ cell area fractions (§3.2). |
| `roads.graphml` + `access_nodes.parquet` | Drivable network from OpenStreetMap via `osmnx`, downloaded once. Each access unit and depot snaps to its nearest drivable node (§2.33). |
| `depots.parquet` | Placeholder depots: the centre of each of four public landowner groups' parcels (§2.40). Replaceable by a user list. |

### 3.2 `space`: spatial layers
Grid, access units, overlap table and spatial indexes. The overlap table is the only link between assignment units and belief units, so "all parcels" or "all cells" is just a different table (§2.3).

### 3.3 `world`: ground truth (per run, from a seed)
- **Land cover:** MLCCS with a random fraction of polygons reclassified (§2.16; default fraction proposed 10%). The belief never sees this version.
- **Buckthorn patches** (§2.39), stored as vector polygons:
  1. **Parents:** cluster centres scattered with density ∝ habitat weight h × exp(broad-scale field, ~300 m).
  2. **Children:** patches scattered around each parent (dispersal distance a setting, default ~50 m), plus isolated patches with no parent (yard plants, seeds dropped by birds).
  3. **Shape:** each patch gets a diameter from the size distribution (default lognormal, median 8 m, 90th percentile 35 m, cap 300 m) and an irregular round outline.
  4. **Prevalence:** the overall intensity is tuned by bisection until ~20% of habitable 30 m cells overlap a patch (§2.31).
- **Look-alike layer:** same machinery with its own table; off by default (§2.34).
- **Alternative generator:** the smooth random-field method, as a setting.
- **Output:** `runs/<id>/truth/patches.parquet` (+ seed).

### 3.4 `observers`: workers, robots, organizations
Built from parts, configured in `observers.yaml` (DESIGN §3.3):

| Part | Human default | Robot default |
|---|---|---|
| movement | survey speed 0.5 m/s, sight radius 5 m, transect spacing 20 m | 0.5 m/s, sight radius 5 m, no open water or deep wetland, battery 2 × 90 min, 10 min swap |
| sensor (hidden truth) | d_i ~ Beta, mean 0.75 (~0.55–0.90); f_i ~ Beta, mean 0.05 (~0.01–0.12), **P3** | d_R = 0.90, f_R = 0.02 |
| GPS error | Gaussian, sd 8 m | Gaussian, sd 3 m (P3) |
| cost (time) | travel + on-site time | 15 min setup and teardown per deployment |
| behavior | small chance of straying from plan, wander sd ~3 m | follows plan, wander sd ~1 m |

Organizations (`organizations.yaml`, §2.37, §2.40): 4 organizations × 4 workers, a depot and a season budget of ~2,700 worker-hours each. 2 robots in a shared pool, available at any depot. All counts adjustable; organization-owned robots, jurisdiction limits and single-organization teams are switches for later.

### 3.5 `travel`
One interface: "time from A to B". Two implementations:
- **road network** (default): `osmnx` graph × traffic factor 1.2 (§2.33);
- **straight-line** fallback (§2.27).

Both add park-and-walk-in time (10 min) and walk instead of driving below 500 m. For speed:
- Times from each depot to every access node are computed once per graph (one shortest-path run per depot) and cached.
- Times between the day's candidates are computed with a fast library (`scipy.sparse.csgraph` or `igraph`) and cached on disk across days and runs.
- Timed in milestone M3; if too slow, fall back to coarser caching.

### 3.6 `field`: path-mode survey simulation (§2.30, §2.36)
For each team member and each assigned access unit:
1. **Planned path:** parallel transects (spacing 20 m) over the habitable part of the unit, oriented along its long axis, walked back and forth.
2. **Actual path:**
   - speed reduced by land-cover class (factors in config);
   - impassable areas (open water) skipped;
   - lateral wander;
   - for humans, a chance of straying.

   Walking stops when the allotted time runs out, so coverage can be partial.
3. **Detections:** each true patch within the sight radius of the actual path is reported with probability d_i, once per visit. **False positives** happen as a random process along the path, scaled so that a fully searched, empty 30 m cell yields a false report with probability f_i (P4). Reported positions get GPS error.
4. **Output:** observation records (§3.7), including the track (one point per 5 s).

A timing check here decides whether the fast no-path mode is needed (§2.36).

### 3.7 `observations`: the record format (the real-data interface)

| Table | Columns |
|---|---|
| observers | observer_id, type (human/robot), organization |
| visits | visit_id, observer_id, date, start, end, access_unit |
| track | visit_id, time, x, y, gps_accuracy |
| reports | visit_id, time, x, y, species, present (bool), [confidence] |

Absence is **implied by the track**: searched with no report. Whether the real app also records explicit absences is **P5**. Real data enters through an adapter that fills these same tables.

### 3.8 `estimator`: joint belief + observer reliability
- **Turning records into cell observations:** for each (observer, belief cell, visit):
  - y = 1 if any report falls in the cell;
  - y = 0 if the searched fraction of the cell's habitable area is ≥ 50% (setting) with no report;
  - otherwise the visit is ignored for that cell.

  Searched fraction = area within sight radius of the track ÷ habitable area.
- **Model:**
  - Each cell c has hidden presence z_c. Its prior odds are logit ψ_c = β0 + Σ_k β_k × (share of land-cover class k in c). β is **learned**, not taken from the true table (§2.16 option 2).
  - Each observer i has detection rate d_i and false-positive rate f_i: P(y=1 | z=1) = d_i and P(y=1 | z=0) = f_i.
  - Beta priors on d_i, f_i: nearly flat by default, robot included (§2.35), with a setting for a starting guess.
  - Constraint d_i > f_i (better than chance, §2.35).
- **Inference (proposed, P6):** **variational Bayes**, a fast, deterministic approximation. In this model it gives a Beta posterior for every d_i and f_i directly, and the reward needs exactly those (reliability uncertainty, §2.11). It runs in seconds per day over ~1M cells with NumPy, warm-started from yesterday's result. A slower **Gibbs sampler** (a sampling method that's slower but more exact) on small areas serves as a correctness check.
- **Belief map** = posterior P(z_c = 1). In v1, cells are independent given land cover: a survey informs unsurveyed cells only through the learned β, not through being nearby. Spatial smoothing is a later option (P6).

### 3.9 `planner`: daily plan
1. **Filters:** none in v1 (§2.4).
2. **Narrowing** to N candidate access units (default 300). The cheap score is expected reward per hour, including travel from the nearest depot. A few slots are reserved for **calibration candidates** (units others have recently surveyed) so that overlap happens.
3. **Crew selection and team formation:** choose 8 of 16 workers within organization budgets (§2.37), and attach robots (≤ 2 per human, ≤ pool size). Mixed-organization teams are allowed; members drive from their own depots (§2.40). Greedy: add the worker or robot that adds the most reward.
4. **Routing:** greedy insertion, a standard heuristic for this "collect the most reward within a time limit" routing problem (the orienteering problem). Each team's day must fit 8 h including travel; robot battery limits apply.
5. **Reward** (§2.11):
   - expected reduction in priority-weighted belief uncertainty (entropy) over the cells the visit would search;
   - plus λ × expected reduction in the variance of the observers' (d, f) posteriors.

   Priority comes from suitability only (§2.13).

**Baselines** (§3.6 in DESIGN): random; perfect-detection (same planner, but assumes d = 1, f = 0 and λ = 0); current practice (needs a definition, **P8**). Later: mixed-integer programming (e.g. OR-Tools), POMCP-style search.

### 3.10 `sim`: loop, calendar, randomness
- **Calendar:** from `calendar.yaml`, weekdays minus holidays (§2.28).
- **Random seeds:** one master seed per run, split into independent streams per component (NumPy `SeedSequence`), so results are reproducible and changing one part's randomness doesn't shift the others.

### 3.11 `metrics`: scoring and logging
Each day:
- belief vs truth at 30 m: Brier score, AUC, calibration curve;
- observer estimates vs truth (P4): error and posterior width;
- hours used, travel share, area searched, overlap.

Written to `runs/<id>/` as Parquet, together with a copy of the full config and the git commit hash.

### 3.12 `experiments`
A sweep runner reads `experiments/*.yaml` (e.g. λ × planner × seed) and runs seasons in parallel across the laptop's cores.

---

## 4. Default settings at a glance

| Setting | Default | Source |
|---|---|---|
| belief cell / truth | 30 m / vector patches | §2.18, §2.39 |
| prevalence target | 20% of habitable 30 m cells | §2.31 |
| patch diameter | lognormal, median 8 m, 90th pct 35 m, cap 300 m | §2.39 |
| broad-scale field | ~300 m | §2.39 |
| reclassified land cover (truth only) | 10% of polygons | proposed |
| season | Apr 1–Nov 30, weekdays minus holidays (~167 days) | §2.21, §2.28 |
| workday | 8 h including travel | §2.21 |
| organizations / workers / out per day / robots | 4 / 16 / 8 / 2 (pool) | §2.32, §2.40 |
| budget | ~2,700 worker-hours per organization per season | §2.40 |
| travel | osmnx × 1.2 + 10 min walk-in; walk if < 500 m | §2.27, §2.33 |
| transect spacing / sight radius / survey speed | 20 m / 5 m / 0.5 m/s | §2.30, proposed |
| robot | d 0.90, f 0.02, 2 × 90 min, 10 min swap, 15 min setup | §2.29 |
| team rules | ≤ 2 robots per human, robot ≤ 500 m from its human, team within 1–2 km | §2.9 |
| reward | priority-weighted entropy + λ × reliability variance | §2.11 |
| estimator prior on robot | none (flat) | §2.35 |
| look-alikes | off | §2.34 |

---

## 5. Build plan

Each milestone ends with something the user can look at. Pilot area first (P2), whole county in M9.

| # | Milestone | Done when |
|---|---|---|
| M0 | Environment: Python 3.12, `pyproject.toml`, test setup (P1) | tests run |
| M1 | Preprocessing on the pilot area | derived files exist; a map of parcels + land cover + grid looks right; no names in any output (checked by a test) |
| M2 | World generator | the user looks at sample patch maps and judges sizes and clustering; the prevalence target is hit |
| M3 | Travel: straight-line, then osmnx + caching | depot→site times look plausible; timing recorded |
| M4 | Observers + path-mode field simulation + records | a plotted day shows planned vs actual paths and reports; timing decides on the fast mode |
| M5 | Daily loop with **known** rates, random + simple greedy planner, metrics | a full pilot season runs; map accuracy improves over the season |
| M6 | Estimator with **unknown** rates | **recovery test:** on synthetic records, estimated (d_i, f_i) converge to the truth as overlap grows (first SQ1 result) |
| M7 | Robots, team formation, budgets | team rules hold in every plan (tested) |
| M8 | Reliability-aware reward (λ), baselines, experiment runner | first SQ3 comparison on the pilot area |
| M9 | Whole county | a full county season runs on the laptop in acceptable time |
| later | SQ2 (historical organizations), spread and treatment, varying rates, look-alikes on, UAVs, money, explicit availability, jurisdiction, organization-owned robots, pre-season robot test | — |

**Tests throughout:**
- unit tests per module;
- the estimator recovery test (M6) as the key correctness check;
- a fixed seed reproduces a run exactly;
- the information-boundary test (§1).

---

## 6. Expected computing load (rough, unverified)
- **Belief:** ~1.8M 30 m cells countywide, a few MB per array.
- **Truth:** ~10⁵ patch polygons.
- **Estimator:** seconds per day.
- **Path mode:** for a day of 8 workers × ~6 h of walking, each step is checked against nearby patches through a spatial index. Probably seconds to a minute per day.
- **Total:** a 167-day county season might then take minutes to an hour. To be measured in M4/M9.

---

## 7. Questions for the user

- **P1. Python environment tool:** `uv` (fast; geospatial packages now ship as ready-made wheels) or conda (conda-forge)? Recommendation: `uv`.
- **P2. Pilot area:** a sub-area with natural areas of several owners plus residential land. Suggestion: **Bloomington**, if Claude's recollection holds: it would contain a Three Rivers park reserve (Hyland Lake), part of the Minnesota Valley National Wildlife Refuge, city parks and suburbs. To be verified in the parcel data. Or the user picks.
- **P3. Human error-rate defaults:** d_i averaging 0.75 (range ~0.55–0.90) and f_i averaging 0.05 (~0.01–0.12) across 16 workers? Robot GPS error 3 m vs humans 8 m?
- **P4. What "true rate" the estimator is scored against.** In the simulated field, detection happens per patch the path passes, while the estimator works per 30 m cell. A cell with three patches is easier to detect than one with a single small patch. Proposal: report two truths. The **nominal** d_i, f_i are the settings. The **effective** cell-level rates are measured from the simulation itself, as the fraction of searched occupied cells each observer actually reported, which is possible because the truth is known. The estimator is judged mainly against the effective rates.
- **P5. Absences in the real app:** does the phone app record explicit "searched here, none found" entries, or only presence reports plus the GPS track? This decides how the real-data adapter works.
- **P6. Estimator method:** variational Bayes as the main method, with a Gibbs sampler as a check? Cells independent given land cover in v1, spatial smoothing later?
- **P7. Planner v1:** greedy crew selection + greedy routing over 300 candidates per day, with exact optimization (mixed-integer programming) later?
- **P8. "Current practice" baseline:** how do crews choose where to survey today? For example: each organization works through its own high-priority sites in a fixed rotation, never revisiting within the season?
- **P9. Searched-fraction threshold:** count a cell as surveyed (a usable "absent") only if ≥ 50% of its habitable area was within sight?
- **P10. Reclassified land cover:** is 10% of MLCCS polygons changed in the truth a reasonable default?
- **P11. Stacked condo parcels:** merge identical geometries into one access unit, as proposed?
- **P12. Outputs:** add `/simulation/runs` to `.gitignore`? Claude won't edit `.gitignore` without a yes.
