# Review of the v1 simulation design

Dec 30, 2026 · @A

Before M0 starts, v1 needs a hard scope line, a decided role for the robot dog, and fixes to how false positives and λ are defined.

## Scope

This review covers the proposal (`main.tex` and the PDF), `CLAUDE.md`, `NOTES-FOR-ALEC.md`, `SPEC.md`, all 183 decisions in `DESIGN.md`, `PLAN.md`, and both diagram pages. `system.html` was rebuilt from SPEC in a scratch copy and matches the shipped page. The large GeoJSON files were not opened.

The design is careful, and two earlier critiques already caught the main budget and identifiability problems. Known mismatches between the proposal and the design (DESIGN F20, NOTES §2–3) are left out unless they affect the simulation.

## Decisions to make before M0

1. **v1 is too big.** It has 42 classes, 19 requirements, 12 milestones, and about 1,400 seasons for the H-T1 robot sweeps alone, before H-T1m, the H-SQ3 comparisons, H-W, H-S and H-LA. Much of the detail (dog stuck events, escort distance by land cover, the escort–dog pair rule, airspace, weather, look-ahead, the whole county) feeds no main hypothesis.
   - Draw a hard v1 line at roughly M0.5–M8: humans, the estimator, the greedy planners, and one robot.
   - Keep the interfaces so the rest can be added later without rework.
   - Drop M11 (whole county) from v1: it answers no hypothesis.
   - M2 builds full drone and dog classes before anything runs; stubs are enough until M8/M9.
2. **The robot story has drifted.** The project is framed as humans + robots vs humans only. The proposal’s robot is the quadruped, used as a reference sensor, and the proposal argues drones won’t work in Hennepin.
   - In the design, the “robots scan first” test (H-T1m) is mainly about the drone, because the dog’s scout role is off (§2.179).
   - The dog’s reference value is weak as configured: its rates are unknown by default, and §2.174 shows that knowing them adds nothing once two humans overlap.
   - Decide what the dog is for in v1. If it is the proposal’s role (calibration and reference for SQ1), it can be modeled much more simply.
3. **Add expert-verified checks as an observer type.** A few visits per season with near-zero false positives, like an ecologist confirming sites (Miller et al. 2011).
   - This is the standard way to anchor false-positive models, and it is cheap to simulate.
   - It is probably the strongest single lever for SQ1, and more realistic than a bench-tested robot.
   - It is not in the design now.
4. **Central robot values look optimistic, and the official verdicts run only at those values (§2.181).**
   - The dog’s d = 0.90 and f = 0.02 beat every human, with no source. A 40 cm-tall camera in buckthorn understory could easily do worse than trained staff.
   - Drone flags reach crews when the drone lands, with a 0-minute processing delay. Real image pipelines usually take hours or until the next day, unless detection runs on the drone. This favours same-day “scan first”.
   - Proposed: central dog = the average human; processing delay = next day, with 0 as a sensitivity run; world sweeps for prevalence and clumping, because the value of scanning first depends on how sparse buckthorn is.
5. **λ isn’t scale-free.** The map term adds up bits over about 49 cells per unit; rough estimate:
   - map term: up to \~15 bits per visit;
   - reliability term (Beta posteriors with tens of observations): around 0.3 bits per visit, shrinking roughly as 1/n over the season.

   At λ = 1 the greedy planner will almost never choose calibration visits. Normalise the two terms or sweep λ on a log scale (1, 10, 100…), and check this early, in M0.5 or M7.
6. **The false-positive rate f has no single definition.**
   - SPEC never says how the field engine generates false reports for humans or dogs. Old PLAN §3.6 scales them per fully searched cell.
   - The estimator uses f × a, where a is the chance a patch came within sight: 0.9 for a 20 m pass, about 1.0 for 10 m. But 10 m transects walk twice the path, so false reports would double while a barely changes. The learned f will be biased.
   - The drone’s f is “per area flown”, a third unit.
   - P(report | occupied) ignores false reports in occupied cells.
   - Fix: define f once (e.g. per hectare looked at) and use the same quantity in the field engine and the estimator.
   - The central f = 0.05 per cell makes roughly one report in five false at 20% prevalence. That seems high for city staff on buckthorn; consider 0.01–0.02 as the central value.

## Smaller model and practical issues

- **Drone permission depends on the landowner.** Fish & Wildlife refuge land and Three Rivers parks likely need permits to fly drones (to confirm). “Allowed land” is one list for humans and drones; add a drone-permission column per owner category.
- **Paths over turf.** “Habitable = 1 − impervious” counts mowed lawns and ballfields, so crews walk transects across them. That wastes human time and inflates the drone’s relative value. Limit planned paths to cells with habitat weight above a setting.
- **Priority weights are heavy-tailed.** Suitability runs 0–78; the federal median is 36.8 vs 10.5 for school land. A few parcels may dominate the weighted Brier score and add noise. Check the distribution on allowed land, consider capping the weights, and report the unweighted score too.
- **By default the estimator knows the exact rules that generate the truth:** the fall-visibility windows and their strength, the drone visibility shape, sight radius, the patch-size distribution and GPS error. The main SQ1 result turns off only two of these. Consider one “everything slightly wrong” setting in the main results.
- **The ρPOMDP is built last (M10) and no main hypothesis uses it.** Decide now how the thesis frames it, e.g. the greedy planner as a one-step policy for the ρPOMDP.
- **The SQ1 research question asks for a detection model learned from telemetry** (route, season, time per location). v1 uses fixed rates per person. F20 #5 covers the SQ1 hypothesis but not the question itself.
- **MLCCS land cover is from 2001–2007.** Fine for a synthetic truth; swap in a newer layer before using real field data.

## Contradictions between the documents

Each row is an older statement that a later decision replaced.

| Where | Says | Current decision |
| --- | --- | --- |
| DESIGN layout | Decisions 42–183 sit under §7 “Discussion log”, so §2 appears to end at 41 | Move them back under §2 |
| DESIGN §3 ρPOMDP table | 16 humans, 4 organizations, 2 robots, look-ahead policy | 8 workers, 1 organization, 1 drone + 1 dog, greedy for H-T1 |
| PLAN §3.6 | One report per patch per visit | Once per occupied cell (§2.130) |
| PLAN §3.8 | Coverage = share of cell searched; y is yes/no | Patch-in-sight probability (§2.136, §2.157); reports split over cells by GPS error (§2.129) |
| PLAN §3.4, §4 | 4×4 workers; robot 2×90 min, ≤500 m, 3 m GPS; roads by default; look-ahead on | §2.150–183 |
| system.html figure 1, SPEC `Visit` read column | Crews see “own team, today only” | Open finds from earlier days are visible too (§2.176); fix the figure text in `build_system.py` |
| system.html one-day figure | Escort walks transects while the dog is still being set up | Setup needs the escort (SPEC §5.2) |
| DESIGN §2.145 | Hidden attributes start with `true_` | All truth is in `World`, `Patch` and `ObserverTruth` (§2.161) |
| PLAN §3.8 | Points to `overview.html` for the estimator math | That page is superseded; move the math into SPEC before M0.5 |

The “one table of current defaults” item on the cleanup list should come before the milestone review, because that review depends on it.

## Small gaps

- `simulation/README.md` lists only the parcel data source. Add the suitability, MLCCS, OpenStreetMap, NOAA station and FAA drone map sources.
- `NOTES-FOR-ALEC.md` is gitignored, so the to-do list isn’t version-controlled. Open question: is that intended?
