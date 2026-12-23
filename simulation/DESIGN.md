# Simulation design: working document

Status: **design reopened 2026-12-17 (session 5) for the forward, agents-first approach (§2.68–74, `SPEC.md`); last session 8, 2026-12-23; no code written yet.** Started 2026-12-03; first design phase ended 2026-12-06.
Keep this file current: when the user decides something, move it from §6 to §2 with the date.

> **Resume here (as of session 8, 2026-12-23):** the design was **reopened** on 2026-12-17 and its direction changed (§2.68–74):
> - the planner also chooses **how** each agent samples a site (sampling strategies);
> - **drones are in v1**, and four team conditions are compared at equal cost: humans only / + drone / + robot dog / + drone + robot dog (§2.75–76);
> - surveys only on publicly owned land by default, an editable list (§2.77, §2.106);
> - the pilot area is **Eden Prairie**, not Bloomington;
> - a hypothesis to test: H0 no difference between human-only and human-robot teams; H1 robots' initial scanning makes human-robot teams better;
> - every hypothesis needs a statement of whether and how the simulation can test it;
> - the design is rebuilt **forwards**: agents and their capabilities first, then objects, getters/setters (who reads and writes what), requirements, a diagram, and only then the planner and build plan.
>
> **Read `simulation/SPEC.md` first** (agents, objects, access tables, Mermaid diagrams and hypotheses). **The only open F-question is F29 (build order), which belongs to step D6.** Answered: F7, F24 (§2.75, §2.77); F28, F21, F22, F23, F12, F1, F2 (§2.79–86, session 6); F13, F10, F3, F14, F13a, F12a, F12b, F2a, F2b, F5, F9, F30, F11, F15, F24a, F31 (§2.76, §2.78, §2.87–107, session 7); F8, F16–F20, F27, F4, F6, F25, F32, F26 (§2.108–119, session 8). **Steps D1 (catalog), D3 (capabilities and strategies) and D5 (hypotheses and testing rules) are done.**
>
> **How to ask (user request, session 6):** only about **two questions per turn**, most important first, each with a small worked example; record each answer here (§2) before asking the next pair. The user rarely has time for many in one session.
>
> **Next step: D2, the user's review of the property tables (SPEC §3)**, in small pieces, one table at a time, starting with the **AccessUnit (parcel) table, §3.2**; explain each in plain language with an example. Then D4 (diagrams, plus the 1–2 page overview, §2.118), then D6 (re-derive PLAN.md; F29 build order). After D6 the user, not Claude, updates the proposal (§2.113).
>
> Work through SPEC.md §9 steps D1–D6 with the user; PLAN.md §0 explains which parts of the old plan are on hold. **No code, and no milestone, until the user says so.** Earlier decisions (§2.1–67) still stand as defaults unless §2.68+ revises them (F28, §2.79).
>
> Pilot area for the data: `MUNIC_NM` "EDEN PRAIRIE" padded with spaces in the GeoJSON (match the prefix `"MUNIC_NM":"EDEN PRAIRIE` with no space after the colon).

---

## 1. Purpose

Field data never has ground truth (true invasive presence, true worker reliability). The simulation does. Its main value is letting us generate a known "true" world and known worker error rates, then check whether the estimator recovers them and whether the planner improves the map.

**Focus (decided):** SQ1 and SQ3 from the proposal. SQ2 (harmonizing historical data from different organizations) comes later. The design should allow historical organizations to be added as observers.

### Experiments the simulation should support

| Experiment | Question | Vary | Measure |
|---|---|---|---|
| SQ1: identifiability | Can per-worker (d_i, f_i) be estimated without ground truth? | Survey overlap, number of robot reference visits, spread of worker reliabilities | Error in estimated (d_i, f_i); convergence speed |
| SQ3: planning | Does a reliability-aware planner beat a perfect-detection planner, current practice, or random? | Planner: reliability-aware vs perfect-detection × greedy vs look-ahead (§2.60), budget, team mix | Map accuracy vs. truth (Brier, AUC, calibration), remaining uncertainty, cost |
| Look-ahead value | What does the ρPOMDP solver gain over greedy one-day planning? | Horizon, simulation budget, λ (including λ = 0, §2.64), seasonal detectability on/off (§2.63) | As above, plus calibration visits chosen and planner compute time |
| Calibration weight | How much re-survey effort is worth it? | λ (weight on reliability uncertainty) | As above |
| Robot value | Gain from adding k robots | k, robot sensor quality, escort overhead | Accuracy gain per unit cost |
| Team condition (H-T1, §2.71) | Do human-robot teams beat human-only teams at equal cost, and is it because robots scan first? | Humans only / + drone / + robot dog / + drone + robot dog (2 × 2, §2.75), at equal cost (§2.76); drone and robot accuracy, speed, canopy effect; scout vs parallel use | Map accuracy at equal cost; break-even region; SPEC §8 |
| Sampling strategy (§2.68) | Does choosing how to search each site help? | Strategy menu, fixed vs planner-chosen, patch model | As above |
| Cell size | Effect of belief cell size on SQ1/SQ3 | 10 / 30 / 100 m | As above |
| Misspecification (later) | Fixed-rate estimator vs. truly varying rates | Varying true rates | Estimation error |
| Prior informativeness (later) | Effect of the starting belief | b0 variants | As above |

---

## 2. Decisions made

All decided 2026-12-03 unless noted.

1. **Scope:** SQ1 + SQ3 first.
2. **Observer types:** humans and quadruped robots in v1. UAVs were only an example: don't implement them, but adding UAVs or other observers later must be straightforward. *(Revised 2026-12-17 by §2.69: drones are now in v1.)*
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
10. **Worker error rates in v1:** fixed (d_i, f_i) per person, different from person to person, for **both the simulated truth and the estimator**. Later, both must be able to vary (with space, time, density, effort, fatigue…). Proposed design: the sensor model is a function of covariates, and v1 makes it a constant. *(Exception, 2026-12-10: the optional seasonal-detectability setting, §2.63, off by default.)*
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

Decided 2026-12-04 (session 2, answers to Q6–Q13):

19. **Cost (Q6):** v1 measures cost in **time** only, since time stands in for money. **Money must be an optional add-on later.** Design the cost model so it returns several quantities (time now, money later) rather than one number. **Travel is a pluggable component.** v1 uses **straight-line** travel, and road-network travel must be possible later (what it needs: §6 Q6a). Where teams start each day is still open (Q6a).
20. **Actions (Q7):** **survey only** in v1. **Treatment** must be possible to add later as an optional action type.
21. **Time horizon (Q8):** v1 is **one season with daily steps**, surveying **April–November** (8 months). A workday is **8 hours including travel**, so survey time is less than 8 h. Hours per day, workdays per season and season dates are **adjustable settings** (true values unknown). Later versions must allow several seasons and other time steps. Calendar details still open (Q8a).
22. **Species (Q9):** v1 models **common buckthorn** only. Species is a parameter, and several invasive species must be possible later. False positives have (at least) two causes: **native look-alikes** and **plain user error**. How to model look-alikes is still open (Q9a).
23. **Ground truth (Q10):** **synthetic** in v1. No known real data source to calibrate against. It must be reasonable (neither almost none nor all of the county) but doesn't need to be precise. Target values still open (Q10a). Possible real sources for later: EDDMapS, MN Dept. of Agriculture, MN DNR, county and partner records.
24. **Robot sensor (Q11):** the robot model isn't chosen yet, so every robot number is a placeholder. v1 treats its error rates as **known** (exact meaning still open, Q11a). **Battery and daily operating limit are adjustable** (true values unknown). Setup and transport time weren't answered: defaults proposed in Q11a.
25. **Movement (Q12):** agents follow **actual paths** through their area. The **actual path can differ from the planned one** because of thick vegetation, steep slopes, stream crossings and similar obstacles. Detail still open (Q12a).
26. **Tooling (Q13):** **Python**, designed to run on the **user's laptop**. (This dev machine: i7-13700H, 20 threads, 62 GB RAM, ~330 GB free; assumed to be that laptop, not yet confirmed.) The simulation must **transfer to real field data later**: real observations enter through the same observation interface (§3.4), and the planner's daily output must be exportable for real crews. The user asked where "MSI" came from: Claude inferred it from the proposal's umn.edu address (MSI is UMN's supercomputing institute). It appeared in no document or prompt and should have been labeled as a guess.

Decided 2026-12-04 (session 2, answers to the first follow-ups):

27. *(Superseded in part by §2.33: road routing is now the v1 default; this formula stays as the fallback.)* **v1 travel time (Q6a):** straight-line distance × **detour factor** (default 1.3) ÷ **average driving speed** (default 40 km/h), plus a fixed **park-and-walk-in time** per site (default 10 min). Workers **walk** between parcels closer than a threshold (default 500 m, 4 km/h). All settings. The user accepted this as "decent enough" for v1, after the caveats in Q6b. Realistic road travel (OpenStreetMap + routing) is a later option behind the same travel interface.
28. **Calendar (Q8a):** **weekdays minus holidays** (~167 days, April–November). Hours per day, and how often crews actually go out, must be adjustable; worker availability (§2.32) covers "not everyone is out every day". Weather loss is an optional setting.
29. **Robot parameters (Q11a):** all robot parameters are adjustable settings. Placeholder defaults: d_R = 0.90, f_R = 0.02, 90 min battery packs, 2 per day, 10 min swap, 15 min setup and teardown, 0.5 m/s survey speed, no access to open water or deep wetland. The **estimator knows the operating parameters** (battery, swap, setup, speed) **but not the detection and false-positive rates**. Whether it starts with a narrow prior or nothing at all is open (Q11b).
30. **Movement (Q12a):** **path-based visits are the default**. The planned path inside a parcel is a set of parallel transects, **default spacing 20 m** for humans (setting). *(Revised 2026-12-17 by §2.68: transects are now one sampling strategy among several, chosen by the planner.)*
31. **Ground-truth prevalence (Q10a):** target ~20% of habitable 30 m cells occupied, solved for automatically, was not objected to. **Clump size was challenged** (see Q10b): the user has seen patches ~10 m wide, so a single 250 m scale is wrong.
32. **Organizations and crews (Q14):** workers belong to **different organizations, each with its own depot and budget**. There is a **pool of workers larger than the number out on any day**. Defaults: **16 workers** across several organizations, **8 in the field per day**, **2 robots**. All counts adjustable. How the daily 8 are chosen, and what a budget means, is open (Q14a).

Decided 2026-12-04 (session 2, answers to round 2):

33. **Travel (Q6b): road routing with osmnx in v1**, if it's fast enough. Build the drivable road graph once from OpenStreetMap with `osmnx` (speeds from speed limits or road-type estimates), route on it, and multiply by a **traffic/stoplight factor** (setting, default 1.2; user suggested 1.1–1.2). Plus park-and-walk-in time (§2.27). **Condition:** it must not make the simulation slow. Plan for speed: the network is static, so travel times are computed once and cached to disk, not recomputed each day. Fast shortest-path code (`scipy.sparse.csgraph`, `igraph` or `pandana`) instead of pure `networkx` for many queries. Parcels snap to the nearest drivable node in v1 (real park entrances later). The straight-line formula of §2.27 remains a selectable fallback. Not yet timed.
34. **Look-alikes (Q9b):** the look-alike layer is **off by default in v1, can be turned on**. Because it's made up and not grounded in real data, its habitat table must be **editable**, and the layer must be **removable** entirely.
35. **Robot rates in the estimator (Q11b): no prior by default**: the robot starts as just another observer with unknown rates, because in reality nothing would be known about it at first. A setting lets the estimator **start with a guess** (a prior of adjustable width). Implications to remember:
    - with no anchor, the estimator needs a mild, standard assumption to avoid flipping labels: observers are better than chance (d > f);
    - the robot's value in v1 then comes from good rates, consistency and being sent to overlap with humans, not from being "characterized". Comparing no prior vs a bench-test prior is a natural experiment for the proposal's claim that a "characterized sensor serves as a reference".
36. **Movement (Q12b):** **path mode** is what the user wants to run. Build it first and time it; add the fast no-path mode (described in §6 Q12b) only if path mode is too slow. *(Revised 2026-12-10: the fast mode is now required anyway, as the look-ahead planner's internal field model, §2.60. Path-mode timing still decides whether the true field simulation uses it.)*
37. **Organizations (Q14a):**
    - **The planner chooses which workers go out each day** (simpler for v1). Availability set from outside (schedules) must be possible later as a setting.
    - **Budget = worker-hours per organization per season.**
    - **4 organizations** by default.
    - **No jurisdiction limits in v1**: crews may survey anywhere. "Crews survey only their own organization's land" must be addable later.
    - **Teams may mix organizations** (setting; can be restricted later).
    - **Robots are kept at each organization's depot**, so humans never travel to collect one. Open details in Q14b.
38. **Ground-truth patches (Q10b):** sizes must **range from small** (new growth, a few plants in a yard) **to large** (30 m+), and the **size distribution must be adjustable**. The user doesn't know typical values. Proposed method in Q10c.

Decided 2026-12-04 (session 2, answers to round 3):

39. **Ground truth is patch-based (Q10c), stored as vector polygons.** Each patch is a polygon (roughly round, irregular edge), not a raster.
    - Patch centers are placed by a cluster point process whose density depends on habitat weight h and a broad-scale "infested area" field. Diameters come from an **adjustable distribution** (default lognormal, median ~8 m, 90th percentile ~35 m, cap ~300 m). The number of patches is solved for to hit the prevalence target.
    - The patch list is the master truth. A raster at any cell size can be derived from it when needed, e.g. "30 m cell occupied if any patch overlaps it" for scoring the belief map. Path-mode detection queries which patches lie within sight of the actual path, using a spatial index (e.g. shapely's STRtree).
    - Rough size estimate, unverified: ~1M habitable 30 m cells × 20% ≈ 200k occupied cells, so on the order of 10⁵ patches. Fine for shapely 2.
    - The smooth random-field method stays as an alternative setting. **Later:** a density per patch.
    - The user confirmed the two-scale idea (item 4 of their reply, read as accepting the explanation).
40. **Organization details (Q14b):**
    - **Robots are a shared pool,** available at whichever depot a team leaves from, with no pickup travel. Organization-owned robots must be possible later (setting).
    - **Mixed teams:** each member drives from their own depot to the first site, and the team forms there.
    - **Defaults:** 4 organizations × 4 workers = 16; 8 in the field per day; ~2,700 worker-hours per organization per season (equal split).
    - **Depots:** placeholder points at the center of each of four public landowner groups' parcels (from the parcel data). Depot locations and count must be replaceable by a list from the user later.

41. **Robot pre-season test (Q11c, 2026-12-04):** **no** pre-season test in v1. Keep the default of §2.35 (no prior on the robot's rates). A pre-season test (giving the estimator a starting guess) must remain an option for future versions. The proposal's phrase "characterized sensor serves as a reference" may need rewording later; not edited.

---

## 3. ρPOMDP mapping and architecture outline

### ρPOMDP mapping (replaced 2026-12-10, §2.67)

How the proposal's ρPOMDP tuple (S, A, Ω, T, O, ρ, b0, C, m) appears in the v1 simulation:

| Element | Proposal | v1 simulation | Where |
|---|---|---|---|
| **S** | (x, θ): presence per raster cell, plus (d_i, f_i) per worker | z_c per 30 m cell ("at least one patch in the cell") plus d_i, f_i per observer, robot included. **Adds** habitat weights β and 150 m block levels (spatial smoothing). The truth itself is vector patches, which the belief never sees. | §2.39, §2.56, §2.59; PLAN §3.8 |
| **A** | (w, q): send worker w to location q | A whole **day plan**: crew, teams with robots, ordered access units, time per unit. It is a joint "macro-action", chosen once per day. | §2.61; PLAN §3.9 |
| **Ω** | Field observations | Records: visits, GPS track, reports (presence, explicit absence, optional size class). These become, per (observer, cell, visit), a coverage a and a report flag y. | §2.52, §2.55; PLAN §3.7–3.8 |
| **T** | State transition | **Identity**: the world is static in v1 (spread and treatment later), and rates are fixed. The seasonal setting makes d depend on the date, but through a known curve, not a state change. | §2.10, §2.20, §2.63 |
| **O** | d = P(detected \| x = 1), f = P(detected \| x = 0) | P(y=1 \| z=1) = d_i × s(date) × a; P(y=1 \| z=0) = f_i × a. s = 1 unless seasonal detectability is on; the estimator knows the shape of s. | §2.52, §2.65 |
| **ρ(b, a)** | Belief-based reward | Expected bits of information about the map (weighted by priority from suitability) + λ × expected bits about the observers' (d, f) | §2.11, §2.13, §2.57 |
| **b0** | Initial belief | Land-cover classes with unknown β (weak prior); block levels start at zero; near-flat Beta priors on every rate, robot included; constraint d > f | §2.16, §2.35, §2.41 |
| **C** | Cost constraints: time, money, humans | Time only: 8 h day including travel; worker-hours per organization per season; robot battery. Money comes later. | §2.19, §2.21, §2.40 |
| **m** | α agents (humans and/or robots) | 16 humans in 4 organizations (8 out per day), 2 robots in a pool; a robot needs a human nearby | §2.9, §2.32, §2.40 |
| Belief update | Implied by the POMDP | Variational Bayes over all records, nightly, warm-started; a Gibbs check on small areas. A fast local "what-if" update inside the planner. | §2.51, §2.60 |
| Policy | Solution of the ρPOMDP | Online tree search (ρPOMCP / PFT-DPW style), 5-workday horizon, greedy rollouts. The greedy one-day policy is a baseline. | §2.60–62 |

> **To update (2026-12-17, §2.68–69):** **A** now also includes the sampling strategy per agent per site and the team makeup; **m** includes drones; **Ω** includes drone and dog flags (F12). The table is rewritten once SPEC.md settles.

**Where v1 differs from the proposal's wording** (the proposal has not been edited):
- S gains β and block levels.
- A is a joint day plan rather than single (worker, location) pairs.
- O includes coverage.
- The robot is not a "characterized sensor" by default (§2.41).

### Original component outline (2026-12-03)

> **Superseded in detail by `simulation/PLAN.md`.** Kept for the record because other sections cite its items. Out of date:
> - item 1: the truth is now patch-based (§2.39);
> - item 5: the estimator method is chosen (§2.51);
> - item 6: the planner is now greedy + look-ahead (§2.60).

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

Suggested build order (superseded by PLAN.md §5):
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

### Forward-approach questions F1–F32 (raised 2026-12-17, session 5; all answered except F29)
Raised by the redesign (§2.68–74), answered in sessions 5–8. Each has a proposed default where Claude has one. Section references point to `SPEC.md`.

**A. Sampling strategies (SPEC §4)**
- **F1. Which strategies in v1?** *Answered 2026-12-20 (§2.84, §2.86): one parallel-lines generator in code, separately named presets per agent type; Figure 3 = transects plus realistic deviations.* Draft menu: parallel transects, random exploration, habitat-guided meander, edge following, hotspot-directed, drone lawnmower, robot sweep. Note: the Figure 3 example in `diagrams/overview.html` *is* parallel transects. Its wobbles, the walk around the pond and the early stop are the realistic deviations that the field engine adds to **every** strategy. Do you see it as a separate strategy ("transects as actually walked") or as the transect strategy? Proposed v1: transects, random exploration, hotspot-directed, drone lawnmower; the rest later.
- **F2. Strategy per agent or per team?** *Answered 2026-12-20: per agent, humans on one team share a preset, presets as in §2.86 (§2.85–86).* Per agent allows "drone lawnmower, then humans hotspot-directed, dog sweeps the rest" within one site task. Proposed: per agent. Are a strategy's parameters (e.g. spacing 10 vs 20 m) also chosen by the planner, or fixed per strategy? Proposed: a few preset variants per strategy (e.g. "transects 20 m", "transects 10 m"), so the menu stays small.
  - **F2a. Revisits of a large parcel** *Answered 2026-12-22 (§2.97): split large parcels into sub-units (d), resume within a unit (a).* (raised in chat earlier in session 5): when a visit runs out of time, does the next visit (a) resume where the last stopped, (b) start at random, (c) go where the belief says most is to be learned, or (d) are very large parcels split into smaller access units at preprocessing? Proposed: (a) for transects, as a setting.
  - **F2b. How are large parcels split?** (raised by the user, 2026-12-22) A plain square grid ignores roads, rivers and open water that cross a parcel, and splitting all 83 large parcels by hand (or optimally) is impractical. Proposed: an automatic, pluggable splitter, good enough rather than optimal: (1) cut along hard barriers (open water and streams from MLCCS; roads from the OpenStreetMap road graph already needed for routing); (2) grid the remaining pieces above the size threshold with squares aligned to the belief grid (210 m = 7 × 7 cells ≈ 4.4 ha), so every belief cell lies in one sub-unit; (3) merge slivers (< 1 ha) into the neighbour they share the longest border with on the same side of a barrier. Output a map of all splits for the user to review. Alternatives as settings: land-cover-based units, hand-drawn units (e.g. a partner's park management units, F27). *Answered 2026-12-22 (§2.98): pluggable rule list; rivers and major roads first, land-cover edges as a secondary rule, small maintenance roads ignored.*
- **F3. Does the strategy change detection itself?** *Answered 2026-12-22 (§2.90): no in v1; strategy-dependent detection and flag-primed false positives are later settings.* Proposed: no. The worker's d and f stay the same; strategies differ only in *where* the worker looks and how much ground is covered. Alternative: e.g. random exploration has lower d (less systematic attention). If yes, the estimator would need to know the strategy per visit.
- **F4. Will real crews follow a recommended strategy?** *Answered 2026-12-23 (§2.115): assumed yes in v1; a compliance setting, 100% by default.* If the phone app will show it, the record format gets a `strategy` field (drafted in SPEC §3.9), and compliance (how closely the track follows the plan) becomes a property of each human.
- **F5. The planner's fast internal model.** *Answered 2026-12-22 (§2.99): coverage curves per (unit, preset).* Look-ahead needs to evaluate thousands of hypothetical days quickly (§2.60), so it can't simulate full paths. Proposed: each strategy also provides a cheap **coverage summary** (e.g. "after t minutes, this share of the site's cells is searched, at this coverage"), precomputed per site and strategy. OK?

**B. Team conditions and drones (SPEC §2, §3.6, §5)**
- **F6. Wording.** *Answered 2026-12-23 (§2.116): yes, "condition" = team makeup, "treatment" = managing plants.* "Treatments at the site level" is read as **experimental conditions (team makeup)**, not herbicide treatment. SPEC calls them *conditions*. Correct?
- **F7. Add "humans + robot dog" (no drone)?** *Answered 2026-12-17: yes, four conditions (§2.75).* With only the three listed conditions, the dog's effect can't be separated from the drone's. A full 2 × 2 (drone yes/no × dog yes/no) can.
- **F8. What varies "at the site level"?** *Answered 2026-12-23 (§2.108): the run sets the available equipment, the planner chooses per site; forced use is a setting, off by default.* Two readings:
  1. **Fleet level:** a run's equipment pool decides the condition (e.g. a whole season with no drones vs with drones). Each condition is a separate set of runs, then compared.
  2. **Site level:** in one run, the planner picks the makeup per site (drone where the canopy is open, dog under closed canopy).

  Proposed: both. The fleet sets what's available (the experiment's condition); the planner decides per site within that. Plus a "forced" setting that makes every site task use one makeup, for the clean H-T1 comparison.
- **F9. When does the drone fly?** *Answered 2026-12-22 (§2.100): planner chooses drone-only or same-day tasks; a `drone_use` setting restricts it.* (a) Same day, same team: it flies first and the humans then work the flags. (b) A separate earlier campaign, e.g. drones fly many sites during leaf-off in April, producing a hotspot layer the planner uses all season. (c) Both. Proposed: (c), with (a) as the default because it matches "identifies hotspots ahead of time" within a team.
- **F10. Drone sensing model.** *Answered 2026-12-22 (§2.88–89): canopy × season model, all numbers placeholders, the estimator knows the visibility table's shape; size-dependent detection (F10.2) is a switch, off in v1.* Original text: The proposal argues drones can't see buckthorn in the understory. But buckthorn holds green leaves longer than natives, so leaf-off windows (early spring, late fall) may make it visible from above. Proposed: drone detection d_D = base rate × canopy openness (from land cover) × season factor; false flags at rate f_D; output = hotspot points with a confidence score. All placeholders, swept in experiments. Do you have a drone and camera in mind, or a source for numbers?
- **F11. Drone operations.** *Answered 2026-12-22 (§2.78, §2.102–103): placeholder operating numbers, all editable; pilot hours count; one certified pilot per organization; three-level airspace layer.* Placeholders needed: flight time per battery (~25–40 min is typical for small drones, unverified), batteries per day, setup time, altitude and footprint, speed. Rules:
  - Does a human have to pilot, and do pilot hours count against the budget? Proposed: yes and yes.
  - FAA Part 107 (visual line of sight, ≤ 400 ft, not over people) and **controlled airspace: Flying Cloud Airport is in Eden Prairie** (confirmed by the user), so parts of the pilot area may need authorization or be no-fly. Proposed: an airspace layer per area (no-fly / authorization needed / free) as a setting. Possible source: the FAA's UAS Facility Maps, which give maximum authorized altitudes near airports (from memory; verify). Still open: should the layer be no-fly, or "allowed with an authorization delay" (e.g. the planner must request it days ahead)?
- **F12. What happens to a drone's or robot dog's flag?** *Answered 2026-12-20: (b) by default, (a) as a switch (§2.83).*
  - **Background.** A flag is the drone or dog saying "probably buckthorn about here", with a confidence. It is not certain: the drone can be wrong (a false flag) and can miss things (no flag where there is buckthorn). The question is what the system does with a flag **besides** telling the humans where to walk.
  - **(a) Guidance only.** The flag only steers humans. The belief map changes only from what humans (and dog *reports*, if the dog makes reports) record. If no human ever visits a flagged spot, the map ignores the flag.
  - **(b) Guidance and evidence.** The flag also counts as evidence in the map, like a report from one more observer whose reliability is unknown and learned, exactly as for each human (SQ1).
  - **Worked example** (made-up numbers). Cell X starts at 20% chance of buckthorn. The drone flags it.
    - *No human visits X this week.* Under (a) X stays at 20%. Under (b) X rises, say to 45%, by how much depending on how reliable the drone has proven so far.
    - *A human then searches X and finds nothing.* Under (a) X drops, say to 8%, from the human's search alone. Under (b) the map weighs the flag against the search, say to 12%. The disagreement is also **data about reliability**: if the drone's flags keep failing to be confirmed by humans, its false-flag rate is estimated high and later flags count less. Under (a) nobody ever measures how good the drone is.
  - **Trade-offs.** (b) uses all the information, learns the drone's and dog's accuracy (which H-T1 depends on), and lets the planner value a scouting flight in the same reward units as a human visit (F31). But it needs a model of what a flag means (how far off its position can be, how big an area it speaks for, what its confidence means), and an error in that model biases the map. (a) is simpler and safer, but wastes information.
  - **Proposed:** (b) as the default, with (a) as a switch, so the two can be compared.
- **F13. The robot dog's role.** *Answered 2026-12-22 (§2.87): all three roles, a dog hotspot-directed preset, speed swept.* It was the independent reference observer (§2.35, §2.41). H-T1 casts it as an initial scanner. Should the planner be able to use it as (a) scout, (b) parallel searcher, (c) calibration overlap with humans, or any of these per site task? Proposed: any, as strategies. Note: its default speed (0.5 m/s) equals the human default, so as a scout it is only useful if it's cheaper per hour, more accurate, or works while humans do something else. Should its speed or cost differ?
- **F12a. What does a flag mean?** (follow-up to F12, asked 2026-12-22) *Answered 2026-12-22 (§2.94, §2.96): 3 m position error, counts in the cell of its point, binary in v1 with the score recorded for later graded use.* Position error, the area a flag speaks for, and what its confidence means. Proposed: position error Gaussian, sd 3 m (placeholder, as the robot GPS, §2.44); a flag counts like a human presence report, as evidence of at least one patch in the cell containing the flag point (§2.59); confidence is simulated (scores higher on average for real patches) and used only to order flags (highest first) and kept in the record; the v1 estimator treats each flag as yes/no, with d_D and f_D the rates at the reporting threshold. Using confidence in the estimator comes later.
- **F12b. Is a drone pass with no flag evidence of absence?** (asked 2026-12-22) *Answered 2026-12-22: yes, with a switch (§2.95).* Proposed: yes, by default. The drone writes a Visit, its flight footprint as coverage and an explicit absence entry per flight, like a human (§2.55). Because the estimator knows the visibility shape (§2.88), a no-flag pass lowers a cell a lot in open land and hardly at all under leaf-on canopy (worked example: prior 20%, f_D 0.02: grassland d 0.72 → 7%; forest in July d 0.08 → 19%). Switch: no-flag = no evidence.
- **F13a. What does the dog output?** (new, 2026-12-22) *Answered 2026-12-22: option 1 (§2.92).* In the scout role its finds steer humans like drone flags; in the calibration role it needs a track and explicit absences, like a human. Proposed: the dog writes Visits, TrackPoints, Reports and explicit absences exactly like a human (it searches the ground at 5 m sight radius), and its presence Reports also act as flags for its teammates' reaction rules. Not yet asked.
- **F14. On-site reaction rules** (§2.72: the planner decides, agents react on site). *Answered 2026-12-22 (§2.91, §2.93): rules never read the belief; a flag check is a Report with `flag_id`; flag reaction is a three-level setting, default preset only.* Draft rules:
  - humans visit drone or dog flags first (nearest first), search a radius around each, then resume their strategy;
  - a human who confirms or rejects a flag records it (this is free calibration data for the drone's and dog's rates).

  Can on-site rules use the belief map (e.g. "search where the map is most uncertain"), or only what the team sensed today? Proposed: only what the team sensed today plus public land cover, so the planner stays the only user of the belief. Is "verify a flag" its own action?
- **F30. Team rules with drones.** *Answered 2026-12-22 (§2.101).* One drone per team at most? Does the pilot have to stay with the drone (no searching while flying)? Can one human pilot a drone and escort a dog? Proposed: ≤ 1 drone per team; the pilot doesn't search while flying; a pilot may also escort.

**C. Hypotheses and testability (SPEC §8)**
- **F15. "Better" at what cost, by which metric?** *Partly answered 2026-12-17: yes, compare at equal cost (§2.76). Metric answered 2026-12-22 (§2.104). Cost measure answered 2026-12-22 (§2.105).* Adding a robot adds effort, so a fair test compares at equal cost. Options: equal human-hours (robots free), equal total hours, or equal money (needs the money add-on, §2.19). Primary metric proposed: end-of-season priority-weighted Brier score of the belief map; secondary: AUC, share of high-priority patches found, time to reach a target accuracy. Which do you prefer?
- **F16. Which H-T variants?** *Answered 2026-12-23 (§2.109): each of the three robot conditions vs humans only; the interaction as an extra result.* Human-only vs (a) any robot, (b) drone, (c) dog, (d) both, (e) interaction. Proposed: the 2 × 2 of F7 with (b), (c) and the interaction.
- **F17. Statistics.** *Answered 2026-12-23 (§2.110): the bar is the gain from 10% more human hours; 98.3% intervals; a trial, then a fixed number of worlds.* What is the smallest difference in the primary metric that would matter in practice? With enough simulated seasons, any tiny difference is "significant", so an effect size threshold is needed, and "no difference" is shown with an equivalence test. Proposed: paired seeds, effect sizes with 95% intervals; 30–50 seeds per condition to start (to be adjusted after a power check).
- **F18. Framing.** *Answered 2026-12-23 (§2.111): yes, report the break-even point.* SPEC §8 classifies H-T1 as **conditionally testable**: the simulation gives a break-even map ("holds when drone detection under the real canopy exceeds X"), not a yes or no, because the result depends on assumed robot numbers. The simulation can also size a field trial (power analysis). Does this framing suit the thesis?
- **F19. Hypothesis list.** *Answered 2026-12-23 (§2.112): three main (H-SQ1a, H-SQ3, H-T1), three supporting (H-SQ1c new, H-LA, H-S); H-SQ1b dropped from the simulation.* SPEC §8.2 drafts H-T1, H-T2, H-SQ1a, H-SQ1b, H-SQ3, H-LA, H-S. Note: the proposal's SQ1 hypothesis (detection varies with density, time, fatigue) is **not testable in simulation**, because the simulation only contains the variation we program; the testable version is "the estimator recovers per-worker rates" (H-SQ1a) and "copes when rates vary" (misspecification). Add, drop or reword any?
- **F20. Proposal.** *Answered 2026-12-23 (§2.113): wait until step D6, then change everything in one pass.* Should the hypotheses (H-T1 especially) and the drone condition go into `reports/proposal/main.tex` now, or wait until the spec settles? Claude has not edited the proposal. Mismatches found 2026-12-23 (proposal vs current design):
  1. the background says aerial sensing "will not work in Hennepin County" (buildings, understory growth), but drones are now in v1;
  2. the system description has only humans and quadruped robots, no drones;
  3. H-T1 (human-robot teams vs humans only) isn't in it;
  4. the simulation isn't mentioned;
  5. the SQ1 hypothesis (detection varies with density, time, fatigue) isn't what the simulation tests (H-SQ1a, H-SQ1c);
  6. the SQ3 question says "higher certainty" while its hypothesis says "accuracy"; the design measures accuracy (a map can be certain and wrong).
- **F31. Reward for scouting.** *Answered 2026-12-22 (§2.107): closed; no separate term.* A drone pass finds nothing directly; it produces flags that make human time more productive. For the planner to choose scouting, the reward must value it: the expected information from flags (if F12 b) plus the better use of human time. Proposed: comes out of the same expected-information reward if flags are observations; otherwise a separate term is needed. Revisit after F12.

**D. The agents-and-objects model (SPEC §1–3, §5–7)**
- **F21. Agent or object?** *Answered 2026-12-20: yes, as proposed (§2.80).* Proposed: Planner, HumanWorker, Drone, RobotDog are agents. Organization is an object in v1 (later an agent that sets schedules or jurisdiction). Estimator is a component, kept apart from the planner so real data can use it. Agree?
- **F22. Parcel as an object.** *Answered 2026-12-20: linked by overlap, cells not clipped (§2.81).* SPEC §3.2 drafts its properties. Parcels and cells are linked many-to-many (a cell can straddle parcel boundaries) rather than parcels "containing" cells. Correct, or should a parcel own its cells (cells clipped at parcel boundaries)?
- **F23. Actions.** *Answered 2026-12-20: a family of management actions, defined now and off in v1; spray drones listed as future only (§2.82).* Draft list in SPEC §5.2. Treatment (spraying) stays **later** (§2.20), but it is defined in the action interface and disabled in v1. Treatment changes the truth, so it needs a dynamic world. Should spray drones be considered as a future capability too?
- **F24. Access permission.** *Answered 2026-12-17: no private residential land in v1, for now (§2.77).* Crews can't walk into private yards without permission. So far every parcel is a candidate (§2.4), including the ~59% residential parcels in Eden Prairie. Add an `access_permission` property (public / with permission / none) in v1, e.g. "public land only" by default? Drones may fly over some land they can't walk on.
  - **F24a. What exactly is allowed land?** (new, 2026-12-17) Options:
    1. **public owners only:** city, county, park district, state, federal, Metropolitan Council, school district, watershed district (from the derived owner category);
    2. option 1 **plus private non-residential** land: commercial, industrial, homeowners'-association common areas (506 "COMMON AREA" parcels in Eden Prairie), large private natural holdings;
    3. **everything except residential tax classes** (residential, condominium, townhouse, zero-lot-line, vacant residential).

    *Answered 2026-12-22 (§2.106): option 1 by default, editable lists; no drone overflight; allowed land scored.* Proposed: option 1 as the default, with the others as settings. Related:
    - May a **drone fly over** private land it can't walk on? Proposed: no in v1 (privacy, and Part 107's "not over people"), as a setting.
    - **Scoring:** buckthorn on private land still exists in the truth, and the map can still estimate it through spatial smoothing. Should the main metric cover only allowed land (what managers can act on) or all land? Proposed: allowed land as the primary metric, all land as a secondary one.
- **F25. Sensing beyond presence.** *Answered 2026-12-23 (§2.117): not in v1; must be addable later.* Should any agent type sense more than presence, absence and size class, e.g. density, plant height, look-alike species, or treatment status (SQ2-style management state)? Proposed: not in v1; the property tables leave room.
- **F26. Time inside a day.** *Answered 2026-12-23 (§2.119): fixed 1-minute steps, our own clock, step length a setting.* On-site reactions (humans going to flags as they appear) need a within-day clock. Options: (a) **event-driven** (the simulation jumps from event to event: arrive, flag, battery swap); (b) fixed ticks (e.g. every 5 s); (c) an agent-based framework such as Mesa. Proposed: (a), written by us and kept small; (c) adds a dependency without much gain at this scale. Note: this is an implementation question, to settle before M0.
- **F27. Why Eden Prairie?** *Answered 2026-12-23 (§2.114): keep editable placeholders; the user hopes to meet a possible partner later.* Is there a partner (e.g. the city of Eden Prairie, which owns 557 parcels there, or Three Rivers) who could provide real depots, site lists or current practice? Those would replace the placeholders in §2.40 and §2.46.
- **F28. Earlier decisions.** *Answered 2026-12-20: yes, all stay as defaults for now (§2.79).* Proposed: every decision in §2.1–67 stays as a default unless the forward re-derivation changes it, and changes are recorded here with dates. Agree, or should any area be reopened entirely?
- **F29. Build order.** Proposed: the build also goes forwards: M0 environment; then agents and objects with their access contracts, tested on one toy parcel; then the world; then field interactions (including drones, dogs and strategies); then the estimator; then the planner. Final order is settled at SPEC §9 step D6.
- **F32. Audience.** *Answered 2026-12-23 (§2.118): SPEC stays a working document; a separate 1–2 page plain-language overview later.* Is SPEC.md (and the polished HTML diagram) meant for readers outside this working process too? If yes, Claude will keep it more formal and self-contained.

### Land-cover follow-ups
- **L1. MLCCS → habitat lookup table.** *Decided (2026-12-03), see §2.17:* the values below are accepted as defaults and must live in an editable configuration file.

  The table is configurable and keyed on `C_NUM` code ranges, with `C_TEXT` keyword overrides. Each polygon gets two numbers:
  - **habitat share:** the fraction of the area that can hold plants (1 − impervious fraction, using the band midpoint)
  - **habitat weight** h ∈ [0, 1]: the relative suitability of that share for the species

  In the true-map model, presence logit = β0 + β_h·h + Z.

  The values are for **common buckthorn** (*Rhamnus cathartica*), the v1 species (§2.22). They are suggestions from general buckthorn ecology (shade-tolerant, invades forest understory and edges, spread by birds, favored by disturbance), **not from a specific source**. Verify them against the proposal's MDA buckthorn reference or the DNR before relying on any result. Glossy buckthorn (*Frangula alnus*) differs mainly in wet habitats: it would be much higher in shrub swamps, fens and wet meadows.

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

### Original questions Q6–Q13
*Answered 2026-12-04, see §2.19–26.* Follow-ups below.

### Plan review questions P1–P12 (all decided 2026-12-06, §2.42–59; full text in `PLAN.md` §7)
Raised 2026-12-04. The user will review and answer them in a later session. Record answers here in §2 and update `PLAN.md`.
- **P1** Python environment tool (`uv` recommended, or conda)
- **P2** pilot area (Bloomington suggested; verify in parcel data)
- **P3** default human error rates and GPS error
- **P4** score the estimator against nominal or effective (measured) error rates
- **P5** does the real phone app record explicit absences?
- **P6** estimator method (variational Bayes + Gibbs check; no spatial smoothing in v1)
- **P7** planner v1 (greedy, 300 candidates per day)
- **P8** definition of the "current practice" baseline
- **P9** searched-fraction threshold for a usable absence (50%)
- **P10** share of land-cover polygons reclassified in the truth (10%)
- **P11** merge stacked condo parcels into one access unit
- **P12** add `/simulation/runs` to `.gitignore`

### Follow-ups from session 2, round 4 (answered 2026-12-04; see §2.41)
- **Q11c. What story does the thesis tell about the robot?** The user asked whether Claude was saying the robot should have a known detection rate. Claude's answer: no. Three options, all one setting (the width of the estimator's starting guess):
  1. **Known exactly.** Not realistic, and not recommended: any error in the assumed rates silently biases every human's estimate.
  2. **Pre-tested reference (narrow-to-moderate prior).** Before the season, the robot is run on a test plot where an expert has verified buckthorn presence, giving e.g. d_R ≈ 0.88 ± 0.05. This matches the proposal's "characterized sensor serves as a reference". It's realistic if a pre-season test is planned. Field accuracy will differ from the test plot, so the prior shouldn't be too narrow.
  3. **Untested, independent observer (no prior; current default, §2.35).** Each observer's rates are learned from how observers agree and disagree where their surveys overlap. Here the robot helps because:
     - it can be sent to overlap with every human;
     - its rates are stable;
     - its errors are likely **independent of the humans' errors**. The agreement-based method assumes errors are independent given the truth. Humans may share mistakes (e.g. all confuse the same look-alike, or all miss the same small seedlings), which biases the method. A robot with different sensing and different failure modes breaks that correlation.

  - Why a robot rather than a human is the natural thing to pre-test: humans could be tested too, but their rates drift (fatigue, learning, season), so one test doesn't stay valid. A robot's rate is stable, so testing it once remains useful.
  - The simulation supports both 2 and 3, and comparing them measures how much a pre-season test is worth, which is a useful thesis result. *Question:* will the real project include a pre-season test of the robot? If yes, option 2 should be the default, matching the proposal. If no, keep option 3 and consider rewording "characterized sensor" in the proposal. Claude has not edited the proposal.

### Follow-ups from session 2, round 3 (answered 2026-12-04; see §2.39–40, and round 4 above)
- **Q10c. Patch-based ground truth.** The user read the two-scale proposal (Q10b) as "patches ≥ 15 m, infestation probability uniform within 300 m cells". It isn't either: both are smooth fields with no blocks and no minimum size, and patch sizes come out indirectly from the scales. Because the user wants to **set the size distribution directly**, Claude proposes replacing the random-field method with an explicit **patch model** as the default (random field kept as an alternative setting):
  1. **Where patches are:** patch centers are scattered with a density that depends on habitat weight h (§6 L1) and a broad-scale "infested area" field. Seeds cluster around parents (a *cluster point process*). That gives both infested areas and isolated small patches (yard plants, bird-dropped seeds).
  2. **How big:** each patch draws a diameter from an **adjustable distribution**. Proposed default: lognormal, median ~8 m, 90th percentile ~35 m, capped at ~300 m. Shape roughly round with an irregular edge.
  3. **How many:** the number of patches is solved for to hit the prevalence target (§2.31).
  4. Later, each patch can carry a **density** (stems per m²) for density estimation.

  A side benefit: the truth can be stored as a list of patches rather than a fine grid, so it doesn't depend on the 5–10 m truth cell size. Detection checks which patches lie within sight of the path. *Question:* adopt this as the default?
- **Q14b. Organization details.**
  1. **Robots:** with 2 robots and 4 organizations, do (a) 2 of the 4 organizations each own a robot, or (b) robots are a shared pool available at whichever depot a team leaves from (no pickup travel)? Proposed: (b) for v1, (a) as a setting.
  2. **Mixed teams' start point:** members of a mixed team start at different depots. Proposed: each member drives from their own depot to the first site and the team forms on site; members still keep to the team distance rules (§2.9).
  3. **Defaults:** 16 workers = 4 per organization. Budgets: 8 workers × 8 h × ~167 days ≈ 10,700 worker-hours a season in total; proposed ~2,700 per organization (equal split).
  4. **Depot locations:** proposed placeholders = central points of four public landowner groups' parcels from the parcel data (e.g. county, a park district, a city, the state), which gives a realistic spread without needing addresses. Or the user picks four locations.

### Follow-ups from session 2, round 2 (answered 2026-12-04; see §2.33–38)
- **Q6b. How good is the v1 travel estimate? (answered in chat; optional check)** Published studies of US road networks typically find road distance ≈ 1.2–1.4 × straight-line, so 1.3 is a central value. The constant 40 km/h is the weaker part: short in-town trips average slower (signals, local streets, ~25–35 km/h), and long trips with freeway segments average faster (~55–70 km/h). So v1 overestimates long trips and underestimates short ones, perhaps by 20–40% at the extremes, but it mostly gets the ordering of near vs far right, which is what the planner needs. **Known bad case:** trips around Lake Minnetonka or across the Mississippi and Minnesota rivers, where the real detour is much larger than 1.3×. Possible cheap improvements, all optional: a distance-dependent speed; a one-time calibration of the two numbers against a sample of OpenStreetMap routes. *Question:* should Claude run that calibration check now (a throwaway script, not simulation code), or wait until coding starts?
  - Facts given about tools (verify against current docs when building): `osmnx` downloads OpenStreetMap roads as a `networkx` graph **and** fills in speeds (from OSM `maxspeed` tags, or imputed per road type) and travel times, and computes shortest-time routes. So no separate speed source is needed, although speed limits ignore traffic and signals and run optimistic. Other routing tools: `networkx`/`igraph` (general graph routing), `pandana` (fast many-to-many travel times), and local routing engines OSRM and Valhalla (Python clients available; OSRM's "table" service gives travel-time matrices quickly), `r5py` (multimodal).
- **Q9b. Look-alike map: where would it come from?** It would be **synthetic**, generated the same way as the buckthorn truth: a second habitat table (keyed on `C_NUM`) giving how likely native look-alikes are in each land-cover class (e.g. high in forest edges and shrub swamps for dogwoods; cherries and plums in woodland edges), plus its own random field, optionally correlated with buckthorn's (they share edge habitat). MLCCS doesn't name look-alike species: checked 2026-12-04, the only matching class is `C_NUM` 21211 "Fruit trees (apple, cherry, plum, etc)", 0.27 km². Real sources, for field use later rather than the simulation: GBIF/iNaturalist occurrence records (presence-only and biased toward where people walk), USFS Forest Inventory and Analysis plots (sparse), DNR native plant community data. *Question:* include the look-alike layer as an option (off by default), on by default, or postpone it?
- **Q10b. Clump size.** The 250 m was a **correlation length**, not a patch size or a minimum: the distance over which the underlying "infestation tendency" stays similar. Actual patches are where the field crosses a threshold, so their sizes vary widely and many are smaller. But one scale can't produce both 10 m patches and large infested stands. Proposal: **two scales** added together, each a setting:
  - a **fine scale** (default ~15 m) for individual patches;
  - a **broad scale** (default ~300 m) for areas that are infested overall, such as a degraded woodlot.

  At 5–10 m truth cells a 10 m patch is 1–4 cells, and it marks a 30 m belief cell as occupied. *Question for the user's field experience:* smallest, typical and largest patch sizes seen, and do patches cluster into infested areas? Claude can show sample maps for the user to judge once code exists.
- **Q11b. What the estimator knows about robot detection.** "Not the detection rate" can mean either:
  1. **narrow prior** (e.g. 0.90 ± 0.03 from bench testing) that surveys update; the robot is still the reference the proposal describes ("characterized sensor");
  2. **no prior at all**: the robot is just another observer whose rates are learned like the humans'.

  Recommendation: option 1 as default, with the prior's width as a setting, so option 2 is just "very wide" and can be an experiment (does the robot still help if nothing is known about it?). Without any anchor the estimator has to assume most observers are better than chance.
- **Q12b. The fast "no-path" mode.** In this mode no route is simulated. For each visit, the simulation computes how much of the parcel's habitable area the worker could cover: time × walking speed × sight width (2 × sight radius), reduced by land-cover speed factors, capped at 100%. It then draws that fraction of the parcel's fine truth cells, randomly or as contiguous strips, and generates detections for those cells only. The output is "cells seen + effort" instead of a GPS track. It skips building transect geometry, clipping it to obstacles and tracing it across the grid, so it should be faster. But it loses things path mode captures: the shape of coverage, GPS error, and partial coverage of 30 m cells.
  - "Keep it for large batches of runs": experiments repeat the whole season many times (e.g. 4 planners × 5 λ values × 3 cell sizes × 20 random seeds = 1,200 seasons). If path mode is slow, the fast mode would be used for those sweeps, after checking on a few settings that both modes give the same conclusions.
  - **Recommendation:** build path mode first and time it. Path mode might be fast enough on this laptop (tracing lines over a grid is cheap with NumPy), in which case the fast mode isn't needed. Add it only if the timing says so. *Question:* agree?
- **Q14a. Organizations, budgets and who works each day.**
  1. **Who is out each day:** (a) availability is given from outside the planner (each worker has a schedule, e.g. random 2–3 days a week, or fixed rosters) and the planner uses whoever is available; or (b) the planner chooses which 8 go out, within budgets. Option (a) is more realistic; (b) lets the planner pick who goes for calibration (SQ1). A mix is possible: availability from outside, and the planner may leave available workers unused.
  2. **Budget:** proposed = **worker-hours per season per organization** (cost is time in v1), optionally also a daily cap.
  3. **How many organizations** by default? Proposed 3 (e.g. county, a park district, a city), with workers split among them.
  4. **Jurisdiction:** may an organization's crew survey only its own or partner land (e.g. a park district crew only in its parks)? Proposed: no restriction in v1, as a setting.
  5. **Mixed teams:** may workers from different organizations form a team together?
  6. **Robots:** do they belong to a separate organization (e.g. the university lab) with its own depot, and does a human from any organization have to collect them there?

### Follow-ups from session 2, round 1 (answered 2026-12-04; see §2.27–32 and round 2 above)
- **Q6a. Travel and daily start points.**
  - **What road-network travel would need (for later):** a road centerline dataset (OpenStreetMap through the `osmnx` package is the easiest: free, with road class and often speed limits; alternatives are MnDOT or Hennepin County street centerlines), speeds per road class, an **access point** per parcel (nearest road node or parking lot; parks usually have specific entrances), and a routing library (`networkx`/`igraph`, or a local routing engine such as OSRM). Only depot→parcel times (one shortest-path run per depot) and times between the day's narrowed candidates are needed, never all pairs.
  - **Proposed v1 travel time:** straight-line distance × a **detour factor** (default 1.3; road distance is typically ~1.2–1.4× straight-line) ÷ average driving speed (default 40 km/h), plus a fixed **park-and-walk-in time** per site (default 10 min). Between nearby parcels (default within 500 m) workers walk (default 4 km/h, slower in dense cover) instead of driving. All are settings.
  - **Daily start point, proposed:** a configurable list of **depots**. Each worker (and each robot) has a home depot; the workday starts and ends there, and the round trip counts toward the 8 h. Until real locations are known, options for placeholders:
    1. a few hand-picked public facilities of likely partner organizations (e.g. a county public-works site, a park-district office), which the user checks;
    2. derived from the parcel data: for each public owner category, a central point of its parcels (crude but needs no outside knowledge);
    3. workers start from home: random points in residential parcels.

    Recommendation: option 1 or 2 for v1. With straight-line travel, the number and spread of depots matter more than exact addresses. Where robots are stored (e.g. the lab) may differ from where crews start.
- **Q8a. Workday calendar.** April 1–November 30 is 244 days, ~174 weekdays, ~167 after federal holidays. Proposed default: **weekdays minus holidays**. Optional settings, off by default: a random fraction of **weather-lost days** (e.g. 10%); per-worker availability (part-time or seasonal staff). Note for later: buckthorn is easiest to spot in early spring and late fall (it leafs out early and stays green after native shrubs drop their leaves), so date-dependent detection is a natural first "varying rates" extension. v1 keeps rates constant (§2.10).
- **Q9a. How look-alikes enter the model.**
  1. **Story only (proposed v1 default):** each worker's single false-positive rate f_i covers both causes. Matches §2.10 exactly.
  2. **Look-alike layer (setting, off by default):** the true world gets a second synthetic map of native look-alike presence (e.g. chokecherry, black cherry, wild plum, dogwoods, native alder-leaved buckthorn; list to verify with MDA/DNR), also driven by MLCCS. Then false-positive chance in a cell = 1 − (1 − e_i)(1 − c_i·L), where e_i is the worker's plain-error rate, c_i their confusion rate and L look-alike presence. False positives then vary in space, so a constant-rate estimator is misspecified; that is the "misspecification" experiment in §1.
  - The same layer could later affect the robot's classifier, and confusion also works the other way (real buckthorn dismissed as a native = a missed detection).
- **Q10a. Ground-truth targets.** Proposed: set **prevalence as a target** and let the simulation solve for β0, rather than setting β0 directly. Proposed defaults, all settings: **~20% of habitable 30 m cells occupied** county-wide (much higher in high-h forest and woodland, near zero in turf and crops); clumping from Z with a **correlation length of ~250 m** and standard deviation 1. Sweeping prevalence and clump size would be an experiment.
- **Q11a. Robot sensor: "known" and the defaults.**
  - **Distribution:** a detection is a yes/no event, so its noise is **Bernoulli** with rates (d_R, f_R), not Gaussian. Gaussian is standard for continuous measurements, e.g. the robot's **position error** (which cell a detection is logged in), and that's where it fits here. If the robot's classifier gives a confidence score, the score could be modeled per class and thresholded into (d_R, f_R).
  - **"Known exactly" vs "tight but uncertain":** both describe what the **estimator** believes about the robot. The simulated truth always has fixed true rates. *Known exactly:* the estimator plugs in fixed numbers and never updates them. If those numbers are slightly wrong, every human's estimate inherits the error, with no warning. *Tight but uncertain:* the estimator has a narrow prior (e.g. from bench tests, like "0.90 ± 0.01") that surveys can update. That's more honest about what pre-deployment testing (the proposal's "characterized sensor") gives you, and it carries the leftover uncertainty into the map.
  - **Proposal:** one setting, the prior's tightness. "Known exactly" is its limit. Plus a separate setting for **mismatch** between the robot's true rates and what the estimator is told (a robustness experiment).
  - **Placeholder defaults (all settings):** d_R = 0.90, f_R = 0.02; battery 90 min per pack (a typical published figure for commercial quadrupeds; verify for the chosen robot), 2 packs per day, 10 min swap; setup and teardown 15 min per deployment; no transport cost beyond its human's travel; survey speed 0.5 m/s; cannot enter open water or deep wetland (by MLCCS class).
- **Q12a. Movement model.** An **"abstract" visit** means not simulating a path at all: "worker spends 2 h on parcel P and covers 60% of its area", with covered cells drawn at random. A **path-based** visit simulates the route itself. The user's answer points to path-based. Proposal:
  - The **planner** picks parcels, order and time budget per team. Inside a parcel, the worker follows a **standard search pattern** (default: parallel transects, spacing e.g. 20 m for humans), which is the planned path.
  - The **actual path** = planned path plus deviations: impassable areas (water, from MLCCS) skipped or rerouted; **speed reduced per land-cover class** (dense shrub, wetland); random wandering and straying (behavior component). Slope needs an elevation model (e.g. the state's LiDAR DEM), so that would be a later option.
  - **Detection:** fine truth cells within a **sight radius** of the actual path (default 5 m, could depend on vegetation) get a detection chance d_i. Output: a GPS track with Gaussian noise (~5–15 m under canopy) plus reported detections with positions, the same shape as the phone-app data.
  - Keep the **abstract mode** as a fast option for large parameter sweeps? (Proposed: yes, but path-based is the default.)
- **Q14. Crew size (new).** How many human workers in v1 (proposed default 8), how many robots (proposed 2, max 5 per §2.9), and do workers belong to **different organizations** with their own depots and budgets (affects Q6a and SQ2 later)?

---

## 7. Discussion log

- **2026-12-03, session 1:** read proposal; profiled both data files; agreed on scope, spatial units, team rules, error-rate approach, daily replanning, and reward (§2); proposed cell size, preprocessing, architecture; withdrew the suitability-as-prior idea; created this file and `CLAUDE.md`. Later the same day: A1 and C1 decided; MLCCS chosen and profiled; land-cover follow-ups L1–L3 raised. Then: L3 decided (data in `simulation/data/`); compared the two MLCCS versions; proposed the L1 habitat table and L2 options; raised L4 and L5. User rule recorded in `CLAUDE.md`: no `rm` on paths built from variables. Then: L2, L4, L5 decided (§2.14–16). Then: user deleted the analysis MLCCS copy and zipped the original as `mlccs-hennepin.zip`; L1 accepted (editable config) and cell size confirmed (§2.17–18). Still open: Q6–Q13.
- **2026-12-04, session 2:** user answered Q6–Q13 (§2.19–26). Claude explained road-network requirements, Bernoulli vs Gaussian noise, known vs uncertain robot rates, and abstract vs path-based visits, and admitted the MSI mention was a guess. Raised follow-ups Q6a, Q8a, Q9a, Q10a, Q11a, Q12a and Q14. Later: user answered them (§2.27–32); Claude explained osmnx and routing tools, the accuracy of the v1 travel estimate, the source of a look-alike map, correlation length vs patch size, and the fast no-path mode. Raised Q6b, Q9b, Q10b, Q11b, Q12b and Q14a. Then: user answered them (§2.33–38): osmnx routing with a traffic factor; look-alikes off by default; no robot prior by default; path mode; planner picks the daily crew; 4 organizations. Claude corrected the user's reading of the two-scale clumping and proposed a patch-based truth model (Q10c). Raised Q10c and Q14b. Then: user accepted the patch-based truth (stored as vector polygons) and the Q14b defaults (§2.39–40). Claude explained the robot's role with and without a prior (independent errors, stable rates) and raised Q11c. Then: user chose no pre-season test for v1 (§2.41). Claude wrote `simulation/PLAN.md` (architecture + build plan, questions P1–P12).
- **2026-12-10, session 4:** the user asked how the estimator computes buckthorn extent and whether it uses the ρPOMDP.
  - Claude explained the estimator with worked examples: it is the ρPOMDP's **belief update**. The v1 planner was a greedy one-day policy, not a ρPOMDP solver. Claude also mapped the proposal's tuple onto the design: same S and O (plus β and block levels, and coverage), static T, ρ used by the planner.
  - The user wanted a full ρPOMDP solver in v1. Claude explained greedy vs look-ahead (worked example: a calibration visit that loses today but pays off later), why exact solving is impossible at this size, online tree search, and what changes in PLAN.md. The user answered all five follow-ups (§2.60–64). Raised P17–P18.
  - Second round: the user answered P17 (a), accepted P18 for now (values must stay editable; robots get the same curve), and had Claude replace the outdated tuple mapping in §3 (§2.65–67). Nothing is open.
- **2026-12-17, session 5:** the user asked whether parcels are the planner's areal unit (yes: access units, with partial coverage of large parcels; Claude raised the revisit gap, now F2a). The user then reopened the design: sampling strategies chosen by the planner, drone team conditions, Eden Prairie, hypothesis H-T1, testability, and a forward, agents-first design with getters/setters and a UML-like diagram. Claude asked four meta questions (answered, §2.74), verified Eden Prairie in the parcel data (§2.70), wrote `SPEC.md` (first draft), revised `PLAN.md` (§0) and recorded F1–F32 for a later session.
  - Second round: the user answered F7 (four conditions), F15 in part (equal cost), F24 (no private residential land; Claude asked which of two readings was meant) and confirmed Flying Cloud Airport (F11, part) (§2.75–78). F12 was rewritten with a worked example; F24a added. The user asked how to render Mermaid diagrams (answered in chat: a VS Code extension or GitHub; nothing installed).
- **2026-12-20, session 6:** the user asked to drop references to where the redesign came from (the meeting) from the docs; Claude reworded SPEC, DESIGN, PLAN, CLAUDE.md and the overview note (no decisions changed). The user asked for open questions a couple at a time, not all at once. Answered F28 (earlier decisions stay as defaults), F21 (agent catalog as drafted), F22 (cells linked to parcels by overlap) and F23 (management actions defined but off in v1; drones only spot) (§2.79–82). That completes the questions for SPEC step D1. Then F12 ((b) default, (a) switch) and F1 (four strategies; Figure 3 is transects) (§2.83–84). The user asked what separates transects from the "drone lawnmower" and whether that is a standard term: Claude explained it is its own shorthand for the lawnmower (boustrophedon) coverage pattern, geometrically the same as transects, and asked whether to merge them. The user liked merging but wondered whether separate strategies would distinguish human and drone movement more clearly; asked for Claude's recommendation. F2: per agent, with presets (§2.85); the user asked which presets. Claude recommended one shared generator with separately named presets, and proposed the v1 preset list; the user accepted both, values to stay editable, humans on a team share one preset, and the dog's hotspot-directed preset waits for F13 (§2.86). Session ended here; next questions suggested in the Resume note. The user checked that the planner picks the parcels for each day and that parcels are the survey unit: yes, per §2.3 and §2.54 (recorded in §2.79).
- **2026-12-22, session 7:** asked F13 and F10 with worked examples (a 12 ha site searched by a human and a dog at 0.5 vs 1.5 m/s; drone detection per land cover in July vs late October). The user accepted the F13 recommendations and the F10 model (§2.87–88): no source for drone numbers yet, so all stay editable placeholders; the estimator knows the shape of the visibility table (e.g. that forest in July has low detection). The user read F10.2 as "perfect detection?"; Claude clarified (it is about patch size, not resolution) and re-asked it with F3. Added F13a. Then the user answered F10.2 (switch, off in v1) and F3 (strategy leaves d and f unchanged in v1) (§2.89–90). Claude asked F14 and F13a. The user answered F14.2 (no belief on site), F14.3 (flag checks as reports with `flag_id`) and F13a (dog reports like a human) (§2.91–92), and asked for the pros and cons of F14.1 (a) vs (b); Claude gave them and proposed a three-level setting, which the user accepted (§2.93). Claude asked F12a and F12b. The user accepted F12a's position error and area and F12b (§2.94–95), and asked what the alternative to treating each flag as a plain yes would be; Claude explained with a worked example and asked F2a with it. The user chose binary flags in v1 (§2.96) and accepted (d) + (a) for F2a (§2.97), but asked how large parcels would be split, given roads and rivers (now F2b). Claude proposed a barrier-first splitter and asked it with F5. The user accepted the splitter as a swappable rule list, with land-cover edges as a secondary rule and only rivers and big roads as barriers (§2.98), and asked whether F5's coverage curves are computed once before any field day and then used for planning. Claude explained (yes; the curve is fixed, its value changes daily with the belief) and asked F9 with it. The user accepted F5 and F9 (§2.99–100) and asked what "settings that force either one" means; Claude explained the `drone_use` setting (a value in the run's config, chosen before a run, which restricts the planner's menu of drone site tasks) and asked F30. The user confirmed `planner_chooses` as the default with the other two values kept for experiments, and accepted F30's rules, adding that more than one drone per team must be possible later with at least one human per drone (§2.101). Claude asked F11 in two parts; the user accepted both (§2.102–103), stressing that every number must be editable in config. Claude asked F15 in two parts. The user accepted the metric (§2.104) and asked whether F15a is about drones taking a pilot's full time while a dog walking alone doesn't take a human's time; Claude explained the two kinds of cost and re-asked F15a; the user accepted (§2.105). Claude asked F24a and F31 (with Eden Prairie land totals by owner and tax class, computed without printing names); the user accepted both (§2.106–107). Claude asked F8 and F16. The user ended the session before answering them; Claude summarized the open questions.
- **2026-12-23, session 8:** updated the stale status text in CLAUDE.md. The user found forced drone use everywhere unrealistic and, after an explanation, accepted F8 (§2.108). F16 explained twice (every condition includes humans; what the interaction is); the user then accepted three comparisons, each against humans only, with the interaction as an extra result (§2.109), and F17 after explanations of the Brier score and the alternative tests (§2.110). The user asked whether the tests can be changed later without rerunning (yes, if the needed outputs are saved). Then accepted the break-even framing, F18 (§2.111), and the hypothesis list, F19 (§2.112). Claude compared the proposal with the design (list under F20); the proposal waits until D6, and the user edits it, not Claude (§2.113). F27, F4, F6, F25 and F32 answered (§2.114–118); step D3 done. F26: Claude proposed an event-driven clock; the user asked about Mesa and suggested 1-minute steps, which was chosen (§2.119). SPEC, PLAN §0 and CLAUDE.md status text brought up to date. Next: step D2.

Decided 2026-12-06 (session 3, answers to PLAN.md §7):

42. **Python environment (P1):** `uv`.
43. **Pilot area (P2):** **Bloomington**. *(Revised 2026-12-17 by §2.70: Eden Prairie.)* Checked in the parcel data (2026-12-06): 31,071 parcels with `MUNIC_NM` = BLOOMINGTON, among them Three Rivers Park District (9 parcels; Hyland), federal and U.S. Fish & Wildlife (MN Valley refuge), state, county, school-district and ~500 city-owned parcels, plus residential land. The clip area is a setting, so another pilot area can be chosen later.
44. **Default error rates (P3):** accepted. Humans: d_i ~ Beta with mean 0.75 (range ~0.55–0.90), f_i ~ Beta with mean 0.05 (range ~0.01–0.12); GPS error sd 8 m for humans, 3 m for robots. **All must be changeable** in `observers.yaml` (distribution type, mean, spread, or a fixed value per worker).
45. **Explicit absences (P5):** the real phone app records **explicit absence entries in addition to the GPS track**. The record format and the simulated field output must therefore support explicit "searched, none found" records, not only absence implied by the track. What exactly one absence entry covers is open (PLAN.md P13).
46. **"Current practice" baseline (P8):** the user doesn't know how organizations choose sites and has no access to their site lists. Use Claude's placeholder: each organization works through its own high-priority sites in a fixed rotation, never revisiting within the season. It must be a replaceable, configurable baseline.
47. **Reclassified land cover (P10):** 10% of MLCCS polygons changed in the truth, as a setting.
48. **Stacked condo parcels (P11):** parcels with identical geometry are merged into one access unit.
49. **Run outputs (P12, partial):** the user added `/simulation/runs` to `.gitignore` (confirmed 2026-12-06). The user asked whether runs are small enough to keep in git instead; see PLAN.md P12.

Decided 2026-12-06 (session 3, second round):

50. **Scoring the estimator (P4):** accepted. Each worker has a **nominal** rate (the per-patch d_i, f_i set in `observers.yaml`) and an **effective** rate (the per-cell rate the worker actually achieved, measured from the simulation using the truth). The estimator is judged mainly against the effective rates; both are reported.
51. **Estimator method (P6):** accepted. Variational Bayes is the main method for jointly estimating the belief map and every observer's (d, f). A Gibbs sampler on small areas checks it. **Change from the proposal: spatial smoothing is required in v1** (the user: "It's important"), so a sighting raises the probability of nearby cells. Which smoothing method is open (PLAN.md P14). It must be a pluggable component that can be switched off ("independent cells") for comparison.
52. **Searched cells (P9): coverage weighting, no hard threshold.** Coverage = the fraction of the cell searched relative to a full survey at the protocol transect spacing. P(report | present) = d_i × coverage, P(report | absent) = f_i × coverage. Visits below a minimum coverage (default 10%, setting) are dropped. Reason: with 20 m spacing and a 5 m sight radius, at most ~50% of a cell's area is ever within sight, so any threshold of 80–90% on raw area would count no cell as searched.
53. **Run outputs (P12):** accepted. `runs/` stays gitignored; small summaries (metrics, figures, configs) go to a tracked `simulation/results/`; what each run saves (daily vs weekly maps, tracks or not) is a setting, so laptop runs stay small. Large sweeps (tens to hundreds of GB) come later and would run on a supercomputer the user has access to, so the experiment runner must also work on a cluster (independent runs, configurable output folder).
54. **Planner v1 (P7):** confirmed: greedy crew selection and greedy routing over ~300 candidate access units per day (count is a setting), planning one day at a time. An exact solver (mixed-integer programming) on small cases measures how far greedy is from optimal; look-ahead planning (e.g. POMCP) comes later. *(Revised 2026-12-10 by §2.60: look-ahead planning is now in v1, built on top of this greedy planner.)*
55. **Explicit absence entries (P13): one entry per visit per species**, meaning "searched this site for this species; nothing found apart from my reports". The GPS track defines where was searched, and coverage weighting (§2.52) turns it into cells. A track without such an entry is not used as absence evidence (setting). The record format also allows point and drawn-area absences for later.
56. **Spatial smoothing (P14): option (b)**, a hidden "infestation level" per **150 m block** (5 × 5 belief cells, size a setting), correlated with neighbouring blocks. A cell's prior combines its land cover with its block's level, so a sighting raises its own block strongly and neighbouring blocks weakly; many searched absences lower them. The estimator never sees the patch polygons. Options (a) direct neighbour coupling and (c) a 30 m field stay possible later; "independent cells" stays as a switch.
57. **Reward units (P15):** both reward terms are measured as **expected information gained, in bits** (expected reduction in entropy). Map term: for each cell, entropy of its presence probability (1 bit at 0.5, 0 at 0 or 1) minus its expected entropy after the visit, weighted by priority, summed over the cells the visit informs (including through the block field). Reliability term: expected information gained about each observer's d and f (mutual information, also in bits; ~1 bit ≈ halving the plausible range of a rate). λ = 1 then means a bit about reliability is worth a bit about the map.
58. **Phone app (2026-12-06):** the user's group is designing the phone app. The user agreed the simulation's record format (PLAN.md §3.7) doubles as a draft data spec for the app; it will likely change over time, so the real-data adapter must absorb format changes. The simulation can also be used to test app design choices (e.g. which fields to record, GPS fix interval).
59. **Patch-size class (P16):** each detection may carry an **optional coarse size class**: single plant / clump < 5 m / patch 5–30 m / > 30 m (classes a setting). The simulation fills it from the true patch size with adjustable misjudgment noise (false positives get a random class) and sometimes leaves it blank (rate a setting). The v1 estimator does not use it; a later version can (size-dependent detection, density mapping, large patches informing neighbouring cells). With or without a class, a report is evidence that **at least one patch is in that cell**, weighted by the worker's reliability; v1 does not estimate how much of a cell is covered.

Decided 2026-12-10 (session 4):

60. **Look-ahead ρPOMDP planner in v1** (revises §2.54). The user: the ρPOMDP is a big part of the proposal, so the simulation should have a full solver right away.
    - **What "full solver" means here:** exact solving is impossible at this size (~10⁵ cells in Bloomington, so ≈ 2^100,000 maps; 12,870 crews of 8 out of 16 before routing). So it is an **online tree search** over beliefs with a belief-based reward (ρPOMCP, Thomas, Hutin & Buffet 2020; PFT-DPW, Sunberg & Kochenderfer 2018; citations from memory, to verify). The exact method is chosen in M9.
    - **Greedy stays and is built first:** it is the candidate generator, the rollout policy and the "greedy" baseline.
    - **Milestones:** new M9 after M8; the whole county moves to M10.
    - **SQ3** becomes a 2×2 comparison: reliability-aware vs perfect-detection belief × greedy vs look-ahead. The mixed-integer-programming check of §2.54 stays.
    - **Consequences:** the estimator gains belief sampling and a fast local "what-if" update, tested against the full fit. The fast no-path mode becomes required as the planner's internal field model (belief only, never the truth; §2.36 revised).
    - **Expectation to remember:** the v1 world is static with fixed rates, so look-ahead's advantage comes mainly from the future value of learning reliability and from budget timing. The gap over greedy may be modest, which is a legitimate result.
61. **Decision step: once per day.** Plans are fixed for the day; no re-planning within the day in v1. It could be added later, e.g. with the phone app pushing updated assignments.
62. **Horizon: 5 workdays** by default, with greedy rollouts and no discount. Horizon, number of candidate plans (default 20), simulations per day and discount are settings.
63. **Seasonal detectability: a setting, off by default.** Buckthorn keeps green leaves into late fall after most natives drop theirs, so detection can rise in October–November, and a look-ahead planner could learn to save sites for fall. When on, true rates vary by date, an exception to §2.10. Details decided in §2.65–66.
64. **λ in the solver:** λ stays a setting. Running the solver with **λ = 0** is an experiment: does look-ahead choose calibration visits on its own, because they pay off later?

Decided 2026-12-10 (session 4, second round):

65. **Seasonal curve in the estimator (P17): option (a).** When seasonal detectability is on, the estimator knows the curve's shape and models d_i × s(date), so the planner can plan for fall. Kept as proposed:
    - (c) "estimator ignores the curve" is a switch, for the misspecification experiment;
    - (b) "estimator learns one shared curve" comes later.
66. **Default seasonal curve (P18): accepted for now.**
    - ×1.0 on d from April to September, rising linearly to ×1.25 by October 15 and held to November 30;
    - d capped at 0.99;
    - f unchanged;
    - an optional early-spring bump, off by default.

    **Robots get the same curve** as humans by default, but the curve is a per-observer-type setting. The user: these values must be **updatable later**, so all of them (dates, multipliers, cap, the curve for d and f, the spring bump) live in an editable per-species config file, not in code. Placeholder values, not from a source; verify with MDA/DNR.
67. **ρPOMDP mapping in §3 replaced** with the updated table, at the user's request. The original component list stays below it because other sections cite its items.

Decided 2026-12-17 (session 5, design reopened):

68. **Sampling strategy is a planner decision**. The path an agent takes inside a site can vary, and this is a parameter in itself: transects, the Figure 3 example in `diagrams/overview.html`, random exploration, etc. The system should **recommend how** humans and robots sample each site. Strategies are pluggable; draft menu in SPEC §4. Revises §2.30. Open details: F1–F5, F2a.
69. **Team conditions, compared at the site level**: humans only; humans + drone (the drone identifies hotspots ahead of time, which requires assumptions about its accuracy); humans + drone + robot dog. **Drones are in v1** (revises §2.2). SPEC calls these *conditions* to avoid confusion with herbicide treatment (F6). Open details: F6–F14, F30.
70. **Pilot area: Eden Prairie** (revises §2.43). Checked in the parcel data 2026-12-17: **22,957 parcels** with `MUNIC_NM` EDEN PRAIRIE; summed `ShapeSTArea` ≈ 93 km² (stacked condos inflate this a little; 3,409 condominium parcels), so on the order of 10⁵ belief cells, similar to Bloomington. Owners (counted by keyword in `OWNER_NM`, names not stored): City of Eden Prairie 557 parcels, names containing "Hennepin" 124, Metropolitan Council 49, Three Rivers Park District 24, State of Minnesota 12, school 11, United States 8 (of which Fish and Wildlife 5). Tax classes: 13,483 residential, 3,250 condominium, 2,892 townhouse, 826 vacant land-residential. The clip area stays a setting.
71. **Hypothesis H-T1**: **H0:** no difference between human-only teams and human-robot teams. **H1:** human-robot teams are better, because robots are better for initial scanning and so determine where humans should spend their effort. Draft analysis in SPEC §8; open details F15–F18.
72. **Testability must be stated for every hypothesis**: whether and how the simulation can test it. Draft in SPEC §8 (three kinds: testable, conditionally testable, not testable in simulation). Framing and list settled in §2.111–112.
73. **Forward, agents-first design**. Define each agent type (planner, humans, drones, robot dogs) with its sensing and action capabilities; no action until an agent reaches a parcel (example action: spraying a weed with herbicide); parcels and other things as objects; data, methods, getters and setters for each; requirements about which agent does what, based on the getters and setters; a UML-like diagram showing composition and relationships. **The design phase is reopened**; M0 waits until the spec is done and the user says to start. Work plan: SPEC §9 (D1–D6).
74. **How the spec is written (meta questions, answered 2026-12-17):**
    - **Diagram:** Mermaid in Markdown as the working source; a polished HTML version later, once the model settles.
    - **Getters and setters:** property tables per class, listing type and units and **who may read and who may write** each property (this also defines the information boundary). Methods as plain-language signatures. No class stubs.
    - **Agent autonomy:** the planner decides (sites, teams, strategies); field agents **react on site** with simple rules (e.g. go to flagged hotspots first).
    - **Documents:** new `simulation/SPEC.md` for agents, objects, requirements, diagrams and hypotheses; `PLAN.md` gets a forward roadmap (§0) with its old component sections on hold; DESIGN.md keeps every past decision and marks revisions.

Decided 2026-12-17 (session 5, second round):

75. **Four team conditions (F7):** humans only; humans + drone; humans + robot dog; humans + drone + robot dog. That is a 2 × 2 design (drone yes/no × dog yes/no), so the drone's and the dog's effects, and their interaction, can be separated. Extends §2.69.
76. **Equal cost (F15, part):** team conditions are compared **at equal cost**, so a robot can't win just by adding effort. Which cost measure (human-hours, total hours, money) and which primary metric are still open (F15).
77. **No private residential land in v1 (F24):** crews don't survey private residential parcels, "for now"; this may change. It is the first entry in the candidate filter chain (revises §2.4, where the chain was empty in v1), so it stays a setting. What exactly counts as allowed land, drone overflight and scoring are open (F24a).
78. **Flying Cloud Airport (F11, part):** the user confirmed that it is in Eden Prairie. Drone operations near it are limited by controlled airspace, so the simulation needs an airspace layer (no-fly or authorization needed) for drones. The rest of F11 is open.

Decided 2026-12-20 (session 6):

79. **Earlier decisions stay as defaults (F28):** every decision in §2.1–67 remains the default "for now", unless the forward re-derivation changes it; any change is recorded here with its date. The user confirmed in the same answer that **parcels are the survey unit and the planner chooses which parcel(s) each team visits each day**. This was already decided (§2.3: parcels are the units of assignment, cost and access, grid cells hold the belief; §2.54: the planner picks from ~300 candidate access units per day; an access unit is a parcel or merged stacked condo parcels, §2.48). A visit to a large parcel may cover only part of it within its time budget (revisits: F2a).
80. **Agent catalog (F21):** agents are Planner, HumanWorker, Drone and RobotDog. Organization is an object in v1 (budget, workers, depot; no decisions), possibly an agent later. The Estimator is a component, kept apart from the planner so it can run on real field data. Settles SPEC §2.1.
81. **Parcels and cells are linked by overlap (F22):** belief cells stay whole 30 m squares; each cell records the share of its area in each access unit (e.g. 70% in P1, 30% in P2), and searching a unit covers only its share of each cell. Cells are **not** clipped at parcel boundaries. Settles SPEC §3.3.
82. **Management actions defined now, off in v1 (F23):** spraying is only one possible action; crews might also, e.g., cut down buckthorn plants. So the interface defines a **pluggable list of management action types** (spray herbicide, cut, others later), each with its own preconditions (e.g. a herbicide license) and its own effect on the truth. All are **switched off in v1**: v1 is about building a solid belief map of invasive species extent; later versions add actions that reduce it (which needs a world that changes during a season). **Drones only spot in v1.** Spray drones are listed as a possible future capability, not given to drones now. Refines §2.20.
83. **Flags are guidance and evidence (F12):** by default (option b) a drone or robot-dog flag both steers humans and counts in the belief map as an observation from an observer whose reliability is learned from the data, as for each human (SQ1). A setting switches to option (a), guidance only, for comparison. Still needed: a model of what a flag means (position error, area it speaks for, meaning of its confidence). Unblocks F31 (the reward for scouting can come from the same expected-information reward).
84. **v1 sampling strategies (F1, mostly):** parallel transects, random exploration, hotspot-directed, drone lawnmower; habitat-guided meander, edge following and robot sweep come later. The Figure 3 path in `diagrams/overview.html` is the transect strategy plus the realistic deviations the field engine adds to every strategy, not a separate strategy. Open: whether the drone lawnmower (geometrically the same as transects) becomes a drone setting of one "parallel lines" strategy.
85. **Strategy per agent, with presets (F2):** each member of a team at a site gets its own strategy (e.g. drone lines first, humans hotspot-directed, dog lines elsewhere). A strategy's parameters are not chosen freely by the planner; each strategy offers a few named presets (e.g. "transects 20 m"), keeping the planner's menu small. Which presets: proposed in session 6, awaiting the user.
86. **One generator, named presets; v1 preset list (F1, F2):** transects, the drone lawnmower (standard terms: lawnmower pattern, boustrophedon path, grid mission) and the robot sweep share **one parallel-lines path generator** in code, but the planner's menu and all outputs use **separately named presets** per agent type, so human and drone movement stay clearly distinct. v1 presets (all values editable placeholders in config, and the list can grow): humans: Transects 20 m (default), Transects 10 m, Random exploration, Hotspot-directed (nearest flag first, 15 m search radius, then Transects 20 m); drone: Grid survey (one altitude, e.g. 30 m, 70% side overlap; a second altitude only if F10 makes detection depend on altitude); robot dog: Dog transects 20 m, Random exploration. **All humans on one team at one site share one preset.** A dog hotspot-directed preset is decided with F13. Full table: SPEC §4.

Decided 2026-12-22 (session 7):

87. **Robot dog roles (F13):** the planner may use a robot dog in any of three roles, chosen per site task:
    - **scout:** the dog searches first; humans then go to its finds first (H-T1's "robots scan first");
    - **parallel searcher:** the dog and the humans split the site and search at the same time;
    - **calibration:** the dog searches ground a human covered (same day or later), so their agreement and disagreement inform both observers' rates (SQ1).

    These are not new strategies: they are the SiteTask's order and area split. H-T1's mechanism test (SPEC §8.2) needs scout and parallel use anyway. **New preset "Dog hotspot-directed":** the dog visits drone flags (nearest first, search radius, then Dog transects 20 m), for the drone + dog condition; it gives drone–dog overlap for estimating both. It reuses the human hotspot-directed generator. **Dog speed:** stays 0.5 m/s by default and is **swept** in H-T1 experiments (e.g. 0.5 / 1.0 / 1.5 m/s). Reason (worked example): at 0.5 m/s a dog scouting a 12 ha site takes as long (~3.3 h of transects) as a human searching it, so scouting can pay off only if the dog is faster or the humans work elsewhere meanwhile. How dog hours count toward cost belongs to F15. Settles the dog preset left open in §2.86.
88. **Drone sensing model (F10, except F10.2):**
    - **detection** d_D(cell, date) = base rate × visibility(land-cover class `C_NUM`, date); **false flags** at rate f_D per area flown; flags carry a confidence;
    - **visibility** is an editable config table keyed on `C_NUM` (like the habitat table, §2.17), with a leaf-on and a leaf-off value per class; the leaf-off windows (buckthorn green while natives are bare, early spring and late fall) are dates in the species config, next to the seasonal curve (§2.66). Example placeholders (base rate 0.80): grassland with scattered shrubs 0.9 leaf-on / 0.9 leaf-off; oak savanna 0.5 / 0.8; deciduous forest 0.1 / 0.6;
    - the user has **no drone or camera chosen and no source** for these numbers yet: every number is a placeholder that must stay editable, and is swept in experiments;
    - **the estimator knows the shape of the visibility table** (which classes and dates have low or high visibility relative to each other, e.g. forest in July far below open grassland) and learns only the base rate and f_D, as for the seasonal curve (§2.65). A switch makes it ignore the shape (misspecification experiment);
    - altitude does not affect detection in v1, so the drone keeps **one Grid survey preset** (§2.86); revisit if F10.2 makes detection depend on patch size.
89. **Size-dependent drone detection (F10.2): a switch, off in v1.** When on, drone detection is multiplied by a factor per patch size class (§2.59), e.g. single plant × 0.3, clump < 5 m × 0.7, patch ≥ 5 m × 1.0 (placeholders, editable). Reason: small plants are often hidden under grass or shrubs (camera resolution, ~1 cm per pixel at 30 m for a typical small drone camera, from memory, is not the limit). Off in v1 to keep it simpler, and because the estimator maps presence per cell without patch sizes, so with the switch on the drone's learned rate would average over sizes (a later misspecification experiment). The user clarified first that this is not about perfect detection.
90. **Strategy does not change detection in v1 (F3):** each worker's d and f are the same under every strategy; strategies differ only in where the worker looks and how much ground is covered. Reason: strategy-specific rates would multiply the unknowns (16 workers × 4 strategies × 2 rates = 128 instead of 32) and make SQ1 much harder. **Later settings:** (a) strategy-dependent detection (e.g. lower d in random exploration, higher near a flag), which would need the strategy per visit in the records (already drafted, SPEC §3.9); (b) **flag-primed false positives**: a human sent to a drone flag is more likely to call a look-alike buckthorn, so human and drone errors become correlated, against the estimator's independence assumption (§6 Q11c).
91. **On-site rules (F14.2, F14.3):** reaction rules may use only what the team sensed today plus public land cover, **never the belief map**; the planner stays its only user. A **flag check** (a human, or a dog on Dog hotspot-directed, searching around a flag) is recorded as an ordinary Report at the flag's location, present yes or no, with a new optional **`flag_id`** field linking it to the flag. This turns on the point absences the record format allowed "for later" (§2.55), and gives the estimator a direct signal of each flag being right or wrong (the calibration data F12 (b) needs). It maps onto the phone app as "checked this flag: yes / no". F14.1 (which presets react to flags) is decided in §2.93.
92. **The robot dog reports like a human (F13a):** it writes Visits, TrackPoints, presence Reports (with confidence) and explicit "searched, none found" entries (§2.55). Its presence Reports also act as flags for its teammates' reaction rules. Reason: without absences, a dog search that finds nothing would carry no evidence, and the calibration role (§2.87) would be impossible.
93. **Flag reaction is a setting with three levels (F14.1):** (a) **preset only** (default): only agents on a Hotspot-directed preset react to flags; (c) **nearby flags**: an agent on another preset checks flags within a radius of its path (e.g. 25 m, editable) and then resumes; (b) **all flags**: every human breaks off to check every flag. The user's view: (a) is simpler to simulate, (b) is closer to what real crews would do. Default (a) keeps the main H-T1 and SQ1 comparisons clean: planned coverage matches actual coverage (planner's fast model, F5), scout and parallel use stay distinct (H-T1 mechanism test), and transect walkers give the drone an unbiased check. Key results are rerun with (c) and (b) as a **robustness check** (does H-T1 hold when crews don't follow the plan exactly?). The planner is always told which level is in effect. Later, the radius and the chance of reacting can become per-human properties (F4).
94. **What a flag means (F12a, position and area):** a flag's position has Gaussian error, sd **3 m** by default (a setting; drones with RTK GPS can do much better); a flag counts like a human presence report: evidence of **at least one patch in the 30 m cell containing the flag point** (§2.59). How the confidence score is used is still open (F12a).
95. **A drone pass with no flag is evidence of absence (F12b), with a switch to turn it off:** the drone writes a Visit, its flight footprint as coverage and one explicit absence entry per flight, like a human (§2.55). Because the estimator knows the visibility shape (§2.88), a no-flag pass lowers open-land cells a lot and leaf-on forest cells hardly at all (worked example, prior 20%, f_D 0.02: grassland, d 0.72 → 7%; forest in July, d 0.08 → 19%). Risk to remember: if the real canopy effect is worse than the visibility table assumes, cells under canopy are lowered wrongly, one more reason to sweep the visibility values. The switch ("no flag = no evidence") stays in case the user changes their mind.
96. **Flag confidence (F12a, rest): binary in v1.** A flag is a plain "yes" (score at or above the drone's reporting threshold); no flag in covered ground is "nothing here" (§2.95). The score is **recorded** in every Flag and used in v1 only to order flags (highest confidence first). **Graded evidence** (e.g. score bands treated as separate observers with their own learned rates; worked example: one band at 96% vs another at 79% instead of 90% for both) is a later setting, once real drone data shows what the scores are worth. Reason: fewer unknowns to learn without ground truth, and no made-up score model driving results.
97. **Revisits of large parcels (F2a): split, then resume.** Parcels above a size threshold (default 10 ha, a setting) are split during preprocessing into sub-units of about 4 ha (a setting); each sub-unit is an access unit the planner chooses using the belief, so the planner, not on-site agents, decides where in a large parcel to search (consistent with §2.91). Within a sub-unit, the next visit **resumes where the last one stopped** (a setting). Sub-units keep their parent parcel's access permission, and a team may visit several neighbouring sub-units in one day. Eden Prairie (checked 2026-12-22): 83 parcels over 10 ha, holding ~17% of the city's parcel area; 4 over 40 ha; largest 82 ha. Worked example: a 40 ha park takes ~11 h of 20 m transects; three 4 h visits cover 100% when resuming vs ~74% with random starts. How to split (roads, rivers): F2b.
98. **Splitting large parcels (F2b): a pluggable, ordered list of rules**, each of which can be swapped in or out later. Default order:
    1. **hard barriers first:** rivers, streams and open water (MLCCS water classes) and **major roads** (from the OpenStreetMap road network already used for routing). Small maintenance or service roads, tracks and paths are **not** barriers. Proposed default road classes (editable list, OSM `highway` tags): motorway, trunk, primary, secondary, tertiary, with their link roads; residential streets, service roads, tracks and paths excluded;
    2. **land-cover edges second** (the user's suggestion, an ancillary rule): a piece still over the size threshold is cut preferably along MLCCS boundaries (e.g. forest vs grassland), where that gives pieces of reasonable size, so units tend to be one habitat;
    3. **grid** whatever is still too big, with squares aligned to the belief grid (default 210 m = 7 × 7 cells ≈ 4.4 ha);
    4. **merge slivers** (< 1 ha) into the neighbour with the longest shared border, never across a barrier.

    Good enough rather than optimal; a map of all splits is produced for the user to review, and single units can be fixed by hand. Hand-drawn units (e.g. a partner's park management units, F27) can replace the rules. Splitting affects planning and travel only, not the belief map, which works on cells.
99. **The planner's fast model uses coverage curves (F5):** for each (access unit, preset), a curve of which cells the preset reaches, in what order and at what coverage, is computed **once before any field day** (from the planned path, with land-cover speed factors, no random deviations) and cached to disk like travel times. It depends only on public data (geometry, land cover, preset), never the truth, so it doesn't change during a season. **Each morning** the planner combines it with the current belief (what's still unknown), the observer posteriors, each unit's resume point (§2.97) and travel times: the curve is fixed, its value changes. Random exploration averages a few simulated walks; Hotspot-directed is estimated at planning time from the expected number of flags (belief × drone visibility) at ~5 min each plus transects for the rest. A test compares predicted with actual coverage from the field simulation. Recomputed only if units or presets change. The field simulation itself still simulates full paths.
100. **When the drone flies (F9): the planner chooses.** Besides same-day team flights (drone flies a site first, humans check its flags), the planner may plan **drone-only site tasks** (a pilot and a drone flying a Grid survey, no ground search) on any day. There is no scripted "campaign" mode: because the estimator knows the visibility shape (§2.88), the planner can find on its own that drone-only days pay off in leaf-off windows. A setting **`drone_use`** in the run's configuration (chosen before a run, not changed during it; the experiment runner can sweep it) restricts the planner's menu: `planner_chooses` (default; both kinds allowed), `same_day_only` (the drone only flies with a ground team at the same site that day), `drone_only_days` (the drone never flies with a ground team; its flags reach humans only through the belief map on later days). The user confirmed: `planner_chooses` is the default; the other two stay as values the simulation can test. Comparing the three at equal cost with paired seeds shows *how* scanning first helps (on-site guidance vs a better map), which supports H-T1's mechanism test. Whatever F11 and F15 decide about counting pilot hours toward cost applies the same way in every setting.
101. **Team rules with drones (F30), all settings:**
     1. **at most one drone per team in v1.** Teams with more than one drone must be possible later (a setting); then a team needs **at least as many humans as drones** (1:1 human:drone ratio or more humans);
     2. **the pilot doesn't search while flying** (FAA Part 107 visual line of sight keeps the pilot's attention on the drone);
     3. **a pilot may escort a robot dog at the same time** (escorting only means staying within 500 m, §2.9), so a one-human team with a drone and a dog is allowed;
     4. **drones don't count toward the ground-robot limits** (max 2 robots per human, 5 robots in total, §2.9); drones are limited by rule 1 and the size of the drone pool.
102. **Drone operating numbers (F11a): placeholders, every one editable in config** (from memory for typical small mapping drones, unverified): 25 min usable flight per battery (makers claim ~40 min; reserve and wind), 6 batteries per day (charged in the vehicle), 5 min swap, 10 min setup, 5 min teardown, 30 m altitude, ~50 m camera footprint at that altitude, ~16 m line spacing (70% side overlap), 5 m/s ground speed, 500 m line-of-sight range from the pilot. Flight time and speed are swept in experiments along with visibility (§2.88). Worked example: ~0.5 ha/min, so a 4.4 ha sub-unit takes ~10 min of flight (~25 min with setup) vs 73 min for a human on Transects 20 m.
103. **Drone rules (F11b):**
     - **pilot hours count against the organization's budget** (time is the cost, §2.19); whether drone hours themselves cost something is F15;
     - each human has a **`can_pilot_drone`** flag (FAA Part 107 certificate); default **one certified pilot per organization** (4 of 16), a setting;
     - **airspace layer per unit**, from the FAA UAS Facility Map ceilings around Flying Cloud Airport (data source from memory; verify at data preparation): no restriction = free to fly; ceiling ≥ 100 ft (the 30 m flights fit) = allowed after a fixed authorization delay (setting, 0 days in v1; LAANC usually authorizes within minutes); 0 ft = **no-fly in v1**, with a later setting allowing it after a long fixed delay (manual authorization can take weeks or months). Settles the no-fly vs authorization question of §2.78.
104. **Primary metric (F15b):** the end-of-season **priority-weighted Brier score** of the belief map against the hidden truth: the average over cells of (predicted probability − truth)², weighted by priority from suitability (§2.13); 0 is perfect, lower is better. **Secondary metrics**, reported but not used to decide H-T1: AUC, share of high-priority patches found during the season, workdays until the Brier score drops below a target. Which cells are scored (allowed land or all land) is F24a.
105. **Equal-cost measure (F15a):** cost = **all human hours** + **w_R × dog operating hours** + **w_D × drone flight hours**.
     - Human time spent on robots is counted automatically, because the simulation tracks what every human does: a drone's pilot is fully occupied for the whole flight (the user's point: a 30 min flight costs 30 min of a human), while a dog's escort only stays within 500 m and can search meanwhile, so a dog costs human time mainly for setup, battery swaps and staying nearby.
     - The weights stand only for the **machines' own cost** (purchase, maintenance, repairs), expressed in human-hours. Rough scale, from memory and unverified: a ~$75,000 quadruped over ~1,500 operating hours ≈ $50/h ≈ 2 human-hours at ~$25/h; a ~$5,000 drone ≈ 0.16.
     - Both weights are editable and **swept** (e.g. w_R ∈ {0, 0.5, 1, 2, 4}, w_D ∈ {0, 0.1, 0.25}); **w = 0** ("only human time counts") is one of the cases. The result is a break-even cost ("dog teams win if a dog-hour costs less than about X human-hours"). With the money add-on (§2.19), w becomes the price ratio.
106. **Allowed land (F24a): public owners only by default**, as an **editable list in config** of allowed owner categories (city, county, park district, state, federal, Metropolitan Council, school district, watershed district) and tax classes, so the other options are just other lists. Eden Prairie (checked 2026-12-22, owners matched by keyword, so approximate; summed parcel areas, inflated a little by stacked condos): public ≈ 785 parcels, ≈ 1,760 ha (city 557 parcels, 1,126 ha); private common areas, farms, vacant commercial or industrial land, railroad and utility ≈ 590 parcels, ≈ 810 ha (option 2 total ≈ 2,570 ha); private commercial and industrial lots ≈ 650 parcels, ≈ 1,300 ha (option 3 total ≈ 3,870 ha); private residential classes ≈ 21,000 parcels, ≈ 5,400 ha. **Drones don't fly over land that isn't allowed** (a setting): flight lines stay inside allowed units, and anything detected outside allowed land is not recorded. **Scoring:** the priority-weighted Brier score on allowed land is the primary metric; all land is a secondary metric (the truth still has buckthorn on private land, and the map still estimates it through spatial smoothing). The user stressed that keeping such choices editable in config is right.
107. **Reward for scouting (F31): closed, no separate term.** Because flags are evidence (§2.83) and a no-flag pass is evidence of absence (§2.95), the expected-information reward already values a drone flight. Worked example (cell at 20%, f_D 0.02): a pass over open grassland (d 0.72) is worth 0.35 bits per cell (~17 bits for a 4.4 ha unit of ~49 cells), over forest in July (d 0.08) 0.01 bits per cell (~0.5 bits). Better use of human time is valued through the Hotspot-directed coverage estimate (§2.99) and the look-ahead.

Decided 2026-12-23 (session 8):

108. **Team conditions (F8): the run sets the equipment, the planner chooses per site.** The condition (§2.75) is fixed for a whole season and decides which equipment is available; within it, the planner decides each morning whether, where and by which team that equipment is used. All main results, including H-T1, use this. Every run also **records how often, where and when drones and dogs were used**, so that "no difference" can be read as "used but didn't help" or "hardly used". **Forced use** (every site task uses the condition's full makeup) is a setting, **off by default**, for checks only: the user found it unrealistic.
109. **H-T1 comparisons (F16):** three official tests, chosen in advance, each against humans only: (1) humans + drone, (2) humans + robot dog, (3) humans + drone + robot dog. Every condition includes humans; there is no robot-only team and no drone vs dog test. The **interaction** (gain of the full team minus the sum of the two separate gains) is reported as an extra result, calculated from the same four sets of runs, to help explain comparison 3: negative = the drone and dog overlap, about zero = the gains add up, positive = they help each other. No pooled "any robot vs humans only" test, because averaging could hide opposite effects.
110. **Statistics for H-T1 (F17), all settings:**
     - **Smallest difference that matters ("the bar"):** the improvement in the primary metric (§2.104) that humans only would get from **10% more human hours**, measured with one extra set of humans-only seasons at 110% hours on the same worlds. The 10% is a judgment call, not from a source.
     - **Reading a result:** the improvement is computed per world (paired, same worlds and worker draws), then averaged with an interval. Whole interval above the bar = meaningfully better; whole interval between −bar and +bar = no meaningful difference (H0); whole interval below −bar = meaningfully worse; anything else = unclear.
     - **Interval width: 98.3%** for each of the three official tests (§2.109), so that the chance of any false alarm across them stays at 5% or less (Bonferroni). Paired t-test p-values are also reported; Wilcoxon signed-rank as a backup check.
     - **Number of worlds:** a trial of ~10 worlds shows how much results vary and fixes the final number (perhaps 30–50); then that many **new** worlds are run, with no adding worlds until a result looks good.
     - The unit of analysis is the **world** (one score per season), not the cell: neighbouring cells in one map are not independent.
     - The analysis is separate from the simulation and works from saved outputs, so tests, the interval width and cell-based metrics can be changed later without rerunning, provided each run saves its final belief and truth per cell (SPEC §8.4).
111. **Framing of H-T1 (F18): break-even, not a single yes or no.** H0 and H1 stay as written; the F17 test (§2.110) is applied at each assumed value of a few key robot numbers (e.g. detection accuracy, speed, machine cost; the exact list and ranges are settled when the experiments are designed), and the result is the point at which human-robot teams become meaningfully better (e.g. "when the drone detects more than about X% in open areas"). Reason: the true robot numbers are unknown, so a single yes or no would mostly reflect the assumed value. The break-even value gives future field trials a specific number to check.
112. **Hypothesis list (F19).**
     - **Main:** H-SQ1a (per-worker reliability can be estimated without the truth from overlapping surveys), H-SQ3 (a reliability-aware planner makes a better map than a perfect-detection planner or current practice), H-T1 (human-robot teams vs humans only).
     - **Supporting:** **H-SQ1c (new):** robot-dog visits that overlap with humans improve the estimates of human reliability, compared at equal cost with seasons without such visits (the proposal's "reference to a ground-based robot"); H-LA (look-ahead vs one-day planning); H-S (planner-chosen strategies vs always transects).
     - **Merged:** H-T2 (drone and dog interaction) is an extra result of H-T1 (§2.109).
     - **Dropped from the simulation:** H-SQ1b (human detection varies with density, time, fatigue), because it isn't testable here; it needs field data. The user said not to worry about it here. The misspecification experiment (§1) stays a "later" option, not a hypothesis.
     - **Later:** H-SQ2 (historical data).
113. **Proposal (F20): no edits until step D6**, so that any other design changes are settled first. **The user makes all proposal edits; Claude never edits the proposal** (user instruction, 2026-12-23). Claude only keeps the mismatch list under F20 in §6 for the user to work from, adding to it whenever a decision departs from the proposal.
114. **Partner data (F27): keep the placeholders, all editable.** The user hopes to meet with a possible partner in Eden Prairie at some point and get more concrete values then (crew sizes, depots, how sites are really chosen). Nothing waits for this. The "current practice" baseline (§2.46) gains most from real values, because H-SQ3 compares against it.
115. **Compliance with the strategy (F4): 100% by default in v1, an editable setting.** Human crews follow the planned strategy with the usual small deviations (wander, straying). Below 100%, a worker ignores the strategy on that share of visits and explores freely (Random exploration); e.g. 80% = 1 visit in 5. Drones and robot dogs always follow their plan. The estimator uses the recorded GPS track, so it still knows what was really searched; the planner's coverage prediction (§2.99) is what becomes too optimistic. Later experiment: how much of the planner's advantage remains as compliance falls.
116. **Wording (F6):** **"condition"** = team makeup (humans only, + drone, + robot dog, + both); **"treatment"** = managing the plants (e.g. herbicide). Used this way in all documents, config names and outputs.
117. **Sensing beyond presence (F25): not in v1**, for simplicity. Agents record presence, absence and the optional size class (§2.59) only. Density, plant height or age, look-alike species and treatment status are left out, but the record format must allow new optional fields to be added later without breaking existing records or code.
118. **Audience (F32):** `SPEC.md` stays a working document. Later (proposed for step D4, with the polished diagram), Claude writes a separate **1–2 page overview in plain language** for outside readers, without question codes or section references. First reader not yet named.
119. **Time inside a day (F26): fixed steps of 1 minute by default**, with our own simple clock; **the step length is an editable setting**.
     - Detection is checked along the **whole path walked or flown during each step**, never only at the position at the step mark (in one minute a human at 0.5 m/s covers 30 m but sees only 5 m to each side; a drone at 5 m/s covers 300 m).
     - Flags and reports keep their exact times; only reactions wait for the next step (30 s on average, under 1% of a 73-minute search).
     - Reasons over an event-driven clock: easier to understand and debug, and interruptions (new flag, low battery) are simply checked each step, with no already-scheduled events to cancel. Speed: 480 steps per 8 h day, about 0.8 million agent updates per season (10 agents, 167 days), vs about 9.6 million at 5 s steps; not yet timed.
     - Check when built: run a few seasons with 30 s steps and confirm that results barely change.
     - **Mesa** was considered and not used: its event clock would replace only the easy part, its agents normally hold a link to the whole model (harder to keep the truth hidden, R1), and version 4 is changing. The clock stays separate from the rest of the code so that it can be replaced later.
