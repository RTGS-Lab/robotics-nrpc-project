# Simulation architecture and build plan (draft for review)

Status: **ON HOLD, 2026-12-17: being re-derived from `SPEC.md` (forward, agents-first approach). Read §0 first.**

Earlier status: **draft, 2026-12-04; partly reviewed 2026-12-06** (P1–P16 all decided, see DESIGN §2.42–59). **Design phase ended 2026-12-06; this is the plan to build from.** **Revised 2026-12-10:** look-ahead ρPOMDP planner in v1 (DESIGN §2.60–64): §3.6, §3.8, §3.9, §4, §5, §6 updated; P17–P18 decided (DESIGN §2.65–66). Start milestones only when the user says to. It refines `DESIGN.md` §3 using every decision in `DESIGN.md` §2 (cited as §2.N). Anything here that isn't in §2 is a **proposal**, and the questions for the user are collected in §7 (P1–P12). No code until the user ends the design phase.

---

## 0. Revision 2026-12-17: the forward approach (read first)

Since 2026-12-17 (DESIGN §2.68–74), the design is being rebuilt **forwards**: agents and their capabilities first, then objects, read/write contracts, requirements and diagrams (`SPEC.md`), and only then the components and build order in this file. For which questions are still open, see the "Resume here" note in DESIGN.md.

**What changes in this plan:**

| Area | Change | Status |
|---|---|---|
| Pilot area | **Eden Prairie** instead of Bloomington (22,957 parcels, 67 km² of land, DESIGN §2.70, §2.163) | decided |
| Observers | **Drones added to v1**; four team conditions (2 × 2): humans only / + drone / + robot dog / + drone + robot dog, compared at equal cost (DESIGN §2.69, §2.75–76) | decided (DESIGN §2.83, §2.87–89, §2.100–103, §2.108, §2.116) |
| Candidates (§3.9) | **Publicly owned land only** by default, an editable list: the first candidate filter (DESIGN §2.77, §2.106); drone airspace layer for Flying Cloud Airport (§2.78) | decided (DESIGN §2.103, §2.106) |
| Field simulation (§3.6) | Planned path comes from a **sampling strategy** chosen by the planner, not always transects (DESIGN §2.68); on-site reaction rules (go to flags first) (§2.74); a within-day clock with fixed 1-minute steps, a setting (§2.119) | decided (DESIGN §2.84–86, §2.90–93, §2.97–99, §2.115, §2.119) |
| Record format (§3.7) | New `strategy` field on visits; new **Flag** record (drone or dog hotspot, with confidence) | draft (SPEC §3.9); flags are evidence by default (DESIGN §2.83) |
| Estimator (§3.8) | Drone and dog flags are observations with their own likelihood by default; a switch makes them guidance only | decided (DESIGN §2.83) |
| Planner (§3.9) | Action = day plan **plus** strategy per agent per site and team makeup; the existing reward already values scouting | decided (DESIGN §2.85, §2.107–108) |
| Experiments (§3.12) | Team-condition comparison at equal cost with paired seeds, break-even sweeps, mechanism test (scout vs parallel); pre-registered metric and effect size; each run saves the final belief and truth per cell | decided (SPEC §8; DESIGN §2.104–105, §2.108–112) |
| Design feedback, 2026-12-29 | One organization with 8 workers, at most 4 per day; ~1,900 h per season with weekly limits and a schedule; one total cost limit per run; scout test by replaying plans; H-T1 on the greedy planner; shared-rate baseline; harder-to-find patches (switch); weather and leaf-off rules for all agents; all truth in `World`, `Patch`, `ObserverTruth` | decided (DESIGN §2.150–165); §3 below still describes the old crew and class layout |
| Build order (§5) | Phase D (specification, no code) first; then humans only through SQ1 and SQ3, then drone, then dog, then look-ahead | order decided (DESIGN §2.172); milestone table drafted, to be approved |

**What stays on hold:** §3 below is the pre-2026-12-17 plan (§5 was rewritten on 2026-12-29). It is kept because most of their content carries over (F28, decided: earlier decisions stay as defaults), but it is **not** to be built from until SPEC §9 step D6 re-derives them.

**Phase D: specification, no code** (detail in SPEC §9). Each step ends with something the user looks at:

| Step | Output | Done when |
|---|---|---|
| D1 | Agent and object catalog | user confirmed the list (F21–F23) ✔ |
| D2 | Property and access (getter/setter) tables; requirements R1–R19 | user reviews the tables ✔ (DESIGN §2.127–137) |
| D3 | Capabilities, actions, sampling strategies, drone model | user picks v1 strategies and drone assumptions (F1–F14, F30) ✔ |
| D4 | Diagrams: Mermaid finalized, then polished HTML | user reviews the diagram |
| D5 | Hypotheses, testability, testing rules | H0/H1 wording, metric and equal-cost rule agreed (F15–F20, F31) ✔ |
| D6 | Re-derive §3 components and §5 milestones from the spec | user approves the new build order |

**Build order after D6 (F29, decided, DESIGN §2.172):** see §5.

---

## 1. The daily loop

```
once:     preprocess data  →  derived files (parcels, land cover, grid, overlap table, road graph)
per run:  generate true world from a seed (buckthorn patches, reclassified land cover)
per workday (~167, April–November):
  1. planner    belief + observer posteriors + resources  →  daily plan
                 (who works, teams, parcels, order, time per parcel);
                 greedy candidate plans scored by look-ahead search (§3.9)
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
    seasonal/buckthorn.yaml   seasonal detectability curve per observer type (§2.63, §2.66)
    observers.yaml        human and robot types: movement, sensor, cost, behavior
    organizations.yaml    organizations, depots, budgets, workers; robot pool
    calendar.yaml         season dates, workdays, holidays, hours per day
    experiments/*.yaml    parameter sweeps
  src/nrpc_sim/           the package (modules in §3)
  tests/
  data/                   gitignored: raw inputs + data/derived/ from preprocessing
  runs/                   outputs, one folder per run (gitignored)
  results/                small summaries worth keeping in git (metrics, figures, configs)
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
- Timed in milestone M1; if too slow, fall back to coarser caching.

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
   - **Good-visibility windows (setting, on by default, DESIGN §2.159, §2.167):** for humans and dogs, the detection chance on a given date is 1 − (1 − d_i)(1 − m × s(date)), with m = 0.5 by default. The window strength s (0–1) comes from `config/seasonal/<species>.yaml`, per observer type (DESIGN §2.66).
4. **Output:** observation records (§3.7), including the track (one point per 5 s).

A timing check here decides whether the **true** field simulation also uses the fast no-path mode (§2.36). The fast no-path mode is **required in any case** as the look-ahead planner's internal field model (§3.9, DESIGN §2.60). There it works from the belief and public layers only, never the truth, and the information-boundary test covers it.

### 3.7 `observations`: the record format (the real-data interface)

| Table | Columns |
|---|---|
| observers | observer_id, type (human/robot), organization |
| visits | visit_id, observer_id, date, start, end, access_unit, species_searched, absence_declared (bool; the explicit absence entry) |
| track | visit_id, time, x, y, gps_accuracy |
| reports | visit_id, time, x, y, species, present (bool), [size_class], [confidence] |

Absence comes from two sources: **explicit absence records** (`present = false`; the real app records them, DESIGN §2.45) and absence **implied by the track** (searched with no report). The simulated field output produces both, so the estimator is tested on the same kind of data the app will deliver. An explicit absence is **one entry per visit per species** ("searched this site for this species, nothing else found"); the track defines the area searched (DESIGN §2.55). Point and drawn-area absences are allowed by the format for later. Real data enters through an adapter that fills these same tables.

### 3.8 `estimator`: joint belief + observer reliability
- **Turning records into cell observations (DESIGN §2.52):** for each (observer, belief cell, visit):
  - coverage a = fraction of the cell searched, relative to a full survey at the protocol transect spacing (capped at 1);
  - visits with a below the minimum (default 10%, setting) are ignored for that cell;
  - y = 1 if any report falls in the cell, otherwise y = 0.

- **Model:**
  - Each cell c has hidden presence z_c. Its prior odds are logit ψ_c = β0 + Σ_k β_k × (share of land-cover class k in c). β is **learned**, not taken from the true table (§2.16 option 2).
  - Each observer i has detection rate d_i and false-positive rate f_i: P(y=1 | z=1) = d_i × a and P(y=1 | z=0) = f_i × a.
  - Beta priors on d_i, f_i: nearly flat by default, robot included (§2.35), with a setting for a starting guess.
  - Constraint d_i > f_i (better than chance, §2.35).
- **Inference (proposed, P6):** **variational Bayes**, a fast, deterministic approximation. In this model it gives a Beta posterior for every d_i and f_i directly, and the reward needs exactly those (reliability uncertainty, §2.11). It runs in seconds per day over ~1M cells with NumPy, warm-started from yesterday's result. A slower **Gibbs sampler** (a sampling method that's slower but more exact) on small areas serves as a correctness check.
- **Spatial smoothing (required in v1, DESIGN §2.51):** the prior odds gain a spatially correlated term, so surveys inform nearby unsurveyed cells. Method (DESIGN §2.56): a hidden infestation level per 150 m block (5 × 5 cells), correlated with neighbouring blocks (a Gaussian Markov random field); the cell's prior odds = land-cover term + its block's level. Pluggable, with "independent cells" kept as a switchable option for comparison.
- **Belief map** = posterior P(z_c = 1).
- **Rate updates as weighted counts (proposed 2026-12-10; confirm in M6):** coverage is handled with a hidden "effectively searched" flag e, which is 1 for any report and has a chance of a(1−d)/(1−a·d) for a no-report visit to an occupied cell (and similarly with f for an empty cell). With q_c = P(z_c = 1):
  - d_i ~ Beta(α + Σ q_c·y, β + Σ q_c·(e − y));
  - f_i ~ Beta(α + Σ (1−q_c)·y, β + Σ (1−q_c)·(e − y)).

  This keeps the Beta updates exact given e. Cell updates use expected logarithms of the rates, so a new worker's reports carry little weight until overlap pins down their rates. Explained with worked examples in `diagrams/overview.html` §"Estimator math".
- **Services for the look-ahead planner (DESIGN §2.60):**
  - **Sampling from the belief:** draw a possible world (presence in given cells, every observer's d and f, β and block levels). The factorized variational posterior makes this direct.
  - **Fast "what-if" update:** given hypothetical cell observations, update a copy of the belief locally: the touched cells, their blocks (approximately) and the involved observers' Beta posteriors, in one pass with no full re-fit. Target: milliseconds per simulated day. A test compares it with the full fit on the same data.
- **Good-visibility windows (on by default, §2.159):** for humans and dogs, P(y=1 | z=1) = [1 − (1 − d_i)(1 − m × s(date))] × a, with m and s **known** to the estimator (DESIGN §2.65, §2.167). The weighted-count update above must be extended for this (M6), because misses avoided by good visibility say nothing about d_i. A switch makes the estimator ignore s (misspecification experiment); learning s comes later.

### 3.9 `planner`: daily plan (look-ahead ρPOMDP planner, DESIGN §2.60)
The planner decides **once per day** (§2.61) in two layers. Layer A is built first (M5–M9); layer B is added in M10. `planner.lookahead = off` gives the greedy one-day planner, which is also a baseline.

#### Layer A: greedy day-plan generator
Also the rollout policy for layer B and the "greedy" baseline.

1. **Filters:** none in v1 (§2.4). *(Revised 2026-12-17: no private residential land, DESIGN §2.77.)*
2. **Narrowing** to N candidate access units (default 300). The cheap score is expected reward per hour, including travel from the nearest depot. A few slots are reserved for **calibration candidates** (units others have recently surveyed) so that overlap happens.
3. **Crew selection and team formation:** choose 8 of 16 workers within organization budgets (§2.37), and attach robots (≤ 2 per human, ≤ pool size). Mixed-organization teams are allowed; members drive from their own depots (§2.40). Greedy: add the worker or robot that adds the most reward.
4. **Routing:** greedy insertion, a standard heuristic for this "collect the most reward within a time limit" routing problem (the orienteering problem). Each team's day must fit 8 h including travel; robot battery limits apply.
5. **Reward** (§2.11):
   - expected information gained about the map, in bits (entropy reduction), priority-weighted, over the cells the visit would search and the cells it informs through the block field;
   - plus λ × expected information gained about the observers' (d, f), also in bits (DESIGN §2.57).

   Priority comes from suitability only (§2.13).

#### Layer B: look-ahead search (online ρPOMDP solver)
An exact solution is impossible at this size: the pilot area (Eden Prairie, ~67 km²) alone has ~10⁵ cells (≈ 2^100,000 maps), and there are 12,870 crews of 8 out of 16 before any routing. So the solver is an **online tree search** over beliefs with a belief-based reward, in the style of ρPOMCP (Thomas, Hutin & Buffet 2020) or PFT-DPW (Sunberg & Kochenderfer 2018). Citations are from memory; verify them. The method is chosen in M9.

Each morning:
1. **Candidates:** layer A produces K candidate day plans (default 20). Diversity comes from varied λ, randomized greedy choices, and the top pick excluded in turn.
2. **Simulated futures** for a candidate, repeated many times:
   1. sample a possible world from the current belief (§3.8);
   2. simulate that day's observations with the internal field model (fast no-path mode, belief only; §3.6);
   3. update a copy of the belief with the fast what-if update (§3.8);
   4. plan the next day with layer A and repeat, out to the horizon H (default 5 workdays, §2.62);
   5. add up ρ over the horizon (discount setting, default 1 = none).
3. **Search:** an upper-confidence rule spends simulations on promising candidates; progressive widening adds candidates. The simulation budget per day (count or wall-clock) is a setting.
4. **Choice:** the candidate with the best mean total is executed.

The reward ρ is the same as in layer A; λ stays a setting, and "solver with λ = 0" is an experiment (§2.64).

**Baselines** (§3.6 in DESIGN): random; perfect-detection (assumes d = 0.99, f = 0.01 and λ = 0, DESIGN §2.168), in both greedy and look-ahead versions; current practice (placeholder rotation, §2.46). **SQ3 comparison:** reliability-aware vs perfect-detection belief × greedy vs look-ahead (2×2); main score from the same full estimator run on every planner's records (DESIGN §2.168). **Optimality check:** mixed-integer programming (e.g. OR-Tools) on small cases measures how far greedy day plans are from optimal (§2.54).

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
A sweep runner reads `experiments/*.yaml` (e.g. λ × planner × seed) and runs seasons in parallel across the laptop's cores, or as independent jobs on a cluster for large sweeps (DESIGN §2.53). Outputs: full data to `runs/` (gitignored; what is saved is a setting), summaries to tracked `results/`.

---

## 4. Default settings at a glance

| Setting | Default | Source |
|---|---|---|
| pilot area | Eden Prairie (`MUNIC_NM`), clip area a setting | §2.70 |
| sampling strategy | chosen by the planner per site from a configured menu; v1 presets in SPEC §4 | §2.68, §2.86 |
| team conditions | humans only / + drone / + robot dog / + drone + robot dog, compared at equal cost | §2.69, §2.75–76 |
| candidate filter | publicly owned land only, an editable list | §2.77, §2.106 |
| drone airspace | layer for Flying Cloud Airport (three levels: free / authorization delay / no-fly) | §2.78, §2.103 |
| drone | placeholder values, all editable (DESIGN §2.88, §2.102) | §2.69, §2.88, §2.102 |
| belief cell / truth | 30 m / vector patches | §2.18, §2.39 |
| prevalence target | 20% of habitable 30 m cells | §2.31 |
| patch diameter | lognormal, median 8 m, 90th pct 35 m, cap 300 m | §2.39 |
| broad-scale field | ~300 m | §2.39 |
| reclassified land cover (truth only) | 10% of polygons | proposed |
| season | Apr 1–Nov 30, weekdays minus holidays (~167 days) | §2.21, §2.28 |
| workday | 8 h including travel | §2.21 |
| organizations / workers / out per day | 1 (the city) / 8 / at most 4 | §2.150, §2.153 |
| drones / robot dogs | 1 / 1 (settings) | §2.166 |
| certified drone pilots | 2 | §2.164 |
| cost limit | 1,900 human-hours per season incl. machine costs; also ~1,000 and ~3,800 | §2.150, §2.155 |
| survey limits | 2 days per worker per week; 80 h per week for the crew | §2.154 |
| hours schedule | even (~54 h a week); compared with saved (80 h in fall / ~48 h otherwise) | §2.152, §2.154, §2.171 |
| weather limits (daily high, precipitation, wind) | humans −5 to 35 °C, < 10 mm; drones 0 to 40 °C, < 1 mm, < 10 m/s; dog 5 to 35 °C, < 1 mm | §2.126, §2.170 |
| harder-to-find patches | off; on: spread 1.0, also 1.5 | §2.151, §2.169 |
| travel | osmnx × 1.2 + 10 min walk-in; walk if < 500 m | §2.27, §2.33 |
| transect spacing / sight radius / survey speed | 20 m / 5 m / 0.5 m/s | §2.30, proposed |
| robot | d 0.90, f 0.02, 2 × 90 min, 10 min swap, 15 min setup | §2.29 |
| team rules | ≤ 2 robots per human, robot ≤ 500 m from its human, team within 1–2 km | §2.9 |
| reward | priority-weighted map information + λ × reliability information (both in bits) | §2.11, §2.57 |
| planner | look-ahead on; decides once per day; 20 candidate plans; horizon 5 workdays; greedy rollouts; no discount; simulation budget per day TBD in M10 | §2.60–62 |
| good-visibility windows | on; fall Oct 15 – Nov 30 at full strength (rising from Oct 1), spring (Apr 20 – May 15 at half) off, on as an extra test; humans and dogs miss half as many patches at full strength (0.25 and 0.75 also tested); drones through the visibility table; f unchanged; shape known to the estimator | §2.63–66, §2.154, §2.159, §2.167, §2.171 |
| spatial smoothing | infestation level per 150 m block, correlated with neighbours | §2.56 |
| estimator prior on robot | none (flat) | §2.35 |
| look-alikes | off | §2.34 |

---

## 5. Build plan

**Order decided 2026-12-29 (DESIGN §2.172): humans first, all the way to the SQ1 and SQ3 results, then the drone, then the dog. This table is a draft of that order, waiting for the user's approval (step D6).** Each milestone ends with something the user can look at. Pilot area first, whole county in M11.

| # | Milestone | Done when |
|---|---|---|
| M0 | Environment: Python 3.12, `pyproject.toml`, test setup (P1) | tests run |
| M0.5 | **Early estimator test** on made-up data: worker, cell, coverage, yes/no; no maps, roads or weather (DESIGN §2.173) | a plot of the error in d and f against overlap (two vs three observers per cell), number of workers, and detection that does or does not depend on patch size; the user decides whether to go on |
| M1 | Map data for Eden Prairie: parcels, allowed land, land cover, grid, roads and travel times, past weather | a map of parcels + land cover + grid looks right; travel times look plausible; no names in any output (checked by a test) |
| M2 | Classes for all objects and **all three agent types**, with their read/write rules, on one toy parcel | a test shows that the planner and estimator can't read the hidden truth |
| M3 | World generator, incl. the harder-to-find-patches switch | the user looks at sample patch maps and judges sizes and clustering; the prevalence target is hit |
| M4 | Field simulation with **humans only**, walking transects; records | a plotted day shows planned vs actual paths and reports; timing recorded |
| M5 | Season loop with **known** error rates: random and simple greedy planner, cost limit, weekly hours, weather, metrics | a full season runs; map accuracy improves over the season |
| M6 | Estimator with **unknown** error rates | recovery test: estimated d and f approach the truth as overlap grows, with and without harder-to-find patches (**first SQ1 result**) |
| M7 | Reliability-aware greedy planner (λ), baselines (perfect-detection, shared rate, current practice, random), experiment runner | planners compared, scored with the same estimator (**first SQ3 result**) |
| M8 | **Drone:** Grid survey, flags, Hotspot-directed search, pilots, airspace | a plotted day shows a flight and the flag checks; humans vs humans + drone at equal cost (**first H-T1 result**) |
| M9 | **Robot dog:** its strategies and roles, escorts, stuck events; Random exploration; all team rules | all four team conditions compared at equal cost; the replay test for "robots scan first" (**H-T1 and H-T1m**); supporting tests H-SQ1c, H-S, H-W |
| M10 | Look-ahead planner (§3.9 layer B): belief sampling + fast what-if update (§3.8), fast no-path field model, tree search | the fast update agrees with the full fit (tested); greedy vs look-ahead (H-LA), incl. λ = 0; planner time per day recorded |
| M11 | Whole county | a full county season runs on the laptop in acceptable time |
| later | SQ2 (historical organizations), spread and treatment, varying rates, look-alikes on, money, explicit availability, jurisdiction, organization-owned robots, pre-season robot test | — |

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
- **Look-ahead planner:** per real day, ~20 candidates × ~50 simulations × 5 simulated days ≈ 5,000 simulated days. With a full re-fit (~2 s) per simulated day that would be ~3 h per real day, far too slow. With the local what-if update (target: milliseconds) and the fast no-path model it should be seconds to minutes. The simulation budget is a setting; measured in M10.
- **Total:** without look-ahead, a 167-day county season might take minutes to an hour; with look-ahead, likely hours. Large sweeps go to the cluster (§2.53). To be measured in M4/M10/M11.

---

## 7. Questions for the user

**Decided 2026-12-06** (details in DESIGN §2.42–49): P1 `uv`; P2 Bloomington (verified in the parcel data); P3 defaults accepted, all changeable; P5 the app records explicit absences; P8 placeholder rotation baseline accepted (user has no real site lists); P10 10%; P11 merge; P12 `/simulation/runs` is now gitignored (by the user), size question open.

**Also decided 2026-12-06:** P4 nominal + effective rates; P6 variational Bayes + Gibbs check, **spatial smoothing in v1**; P9 coverage weighting; P12 `runs/` ignored, `results/` tracked, save options, cluster later.

**Also decided 2026-12-06:** P7 greedy + ~300 candidates, one day at a time (DESIGN §2.54); P13 one absence entry per visit per species (§2.55).

**Also decided 2026-12-06:** P14 option (b), 150 m blocks (DESIGN §2.56); P15 both reward terms in bits (§2.57); the user's group designs the phone app (§2.58).

**Also decided 2026-12-06:** P16 optional coarse size class on detections, recorded but unused by the v1 estimator (DESIGN §2.59).

**Decided 2026-12-10:** look-ahead ρPOMDP planner in v1 as M9 (now M10), after greedy; decides once per day; horizon 5 workdays; seasonal detectability as a setting; λ stays, "λ = 0" is an experiment (DESIGN §2.60–64).

**Also decided 2026-12-10:** P17 option (a): the estimator knows the seasonal curve's shape; "ignore" is a switch, "learn" comes later (DESIGN §2.65). P18 default curve accepted for now, same for robots, every value editable in `config/seasonal/` (§2.66).

**Still open:** none of P1–P18. The record format is the draft data spec for the group's phone app and will change over time.

**Revised 2026-12-17:** P2 is now **Eden Prairie** (DESIGN §2.70). Questions **F1–F32** (forward approach) are in DESIGN §6; all are answered (F29 on 2026-12-29).
