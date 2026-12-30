I'll unpack the project and read the proposal, the simulation docs, the diagrams and the sample data, then give you a consolidated review.

I read everything in the zip: the proposal and its figure, CLAUDE.md, all three design docs (all of DESIGN.md, including the decision log), the diagram script, and the rendered `system.html`. I didn't open the large GIS data files. Overall the design is careful. Keeping the truth hidden, using the record format as the interface for real data, comparing teams under one cost limit, setting the effect-size bar in advance, and building humans first are all good choices. My concerns are mostly about scope, what the experiments can actually show, and documents that have drifted apart. Most important first:

## Main risks

**1. Version 1 is really the whole thesis, and the estimator gets tested too late.**
- The spec has 42 classes, 19 requirements, three agent types, nine presets, road routing, NOAA weather, an airspace layer, parcel splitting, stuck rates and escort rules.
- The estimator only arrives at M6, after map data, roads, weather, all the classes, the world generator, the field engine and the season loop. If SQ1 doesn't work, everything built before it was wasted effort.
- **Suggestion:** right after M0, add a small estimator test on made-up data with no maps: observer, cell, coverage, yes/no. Vary the overlap and the number of observers.
- Also slim M1. Straight-line travel, weather off and no airspace already exist as fallbacks or switches, so use them first.

**2. Estimating error rates without ground truth is the central scientific risk, and the design switches off the usual fix.**
- Royle & Link (2006) showed even low false positive error rates can induce extreme bias in estimates of site occupancy when they are not accounted for.
- Miller et al. (2011) get around this by relying on study designs where a subset of detections is of a type or method for which false positives can be assumed to not occur.
- Ferguson et al. go further: according to them, standard occupancy data can't tell false negative from false positive detections when the models make few assumptions about parameter values.
- Your design gives the dog no prior (§2.35, §2.41) and relies only on the assumption that every observer is better than chance (d > f).
- With roughly 1.5–4 passes per season, and a planner that spreads people out, two specific workers may rarely survey the same cells. When one worker's visits are bunched in one area, the block-level smoothing and the habitat weights can soak up that worker's effect.
- **Suggestions:**
  - Make the test of the dog's value to the human estimates (H-SQ1c) compare "dog with an informative prior" against "no prior". This also matches the proposal's "characterized sensor".
  - Report how much pairwise overlap each run actually produced.
  - Cite these papers. The proposal only cites MacKenzie 2002, which handles false negatives only.

**3. The default world is built to suit the estimator.**
- Detection is drawn once per occupied cell, whatever amount of buckthorn the cell holds.
- The estimator's assumed patch sizes default to the true distribution.
- The truth generator (habitat × broad field) has nearly the same shape as the estimator (land-cover weights + block level).
- Harder-to-find patches are the only built-in mismatch, and that switch is off by default.
- You dropped H-SQ1b as untestable. Whether real detection depends on density can't be tested here. But "does the estimator still work if detection depends on density or patch size" can be, and it's cheap because patches already have sizes. I'd add that switch in v1. It's also the proposal's own SQ1 claim.

**4. For the dog, the result of the human–robot team test (H-T1) is mostly fixed in advance by the assumptions.**
- By default the dog has to stay in view of its escort. In the scout and calibration roles, that human walks with the dog and doesn't search.
- On top of that, the dog has the same speed as a human (0.5 m/s), a 3 m sight radius instead of 5, about 66% of days workable, stuck events, and a machine cost (w_R) on top.
- **So scouting can never beat letting that human search,** unless the dog's speed sweep goes well above 0.5 m/s.
- The parallel role is roughly break-even. For 1.5 cost-hours, a human plus a dog sweeps about 10×0.75 + 6×0.9 ≈ 12.9 m of effective swath, against 11.25 for 1.5 humans, before setup, battery swaps and stuck time.
- That's a valid break-even result. But consider limiting the dog in v1 to the calibration and parallel roles, which is where its SQ1 value lies. You could then postpone scouting and the dog's hotspot-directed preset, and with them several pairing and escort rules (§2.144, §2.162).

**5. The drone may barely be able to fly in Eden Prairie.**
- 83% of the public land is within 4 miles of Flying Cloud Airport, and the FAA drone-map ceilings are marked "not checked yet" (§2.163).
- If many grid squares are 0 ft, most of the drone arm is no-fly. Check this before building anything for drones; it could even change the choice of pilot area.

**6. The replay test for "robots scan first" (H-T1m) leans toward H1.**
- The day plans being replayed were made from the "flags shown" run's own beliefs, so they suit that run. The flags-hidden replay carries out plans that don't match its own situation.
- **Fix:** also run the reverse (plans from a flags-hidden run, replayed with flags shown) and average the two directions.
- **Pairing:** separate random streams per component won't keep runs paired once paths diverge. Tie each detection draw to (observer, cell, visit) so the same encounter gives the same result in both arms. This applies to every paired comparison.

**7. Enforcing access rules on every attribute will be expensive.**
- R1 and R17, plus rules like "A (own team, today)" and "P (morning snapshot)", amount to a framework of their own.
- Enforce the boundary at the interfaces instead: the planner and estimator receive a public view plus the records, and can't import the truth module. Keep the tables as documentation.
- Also say plainly in the overview that this is a central planner directing agents that follow rules. Readers who see "agent-based simulation" will expect autonomous agents.

**8. The sweeps could run to tens of thousands of seasons.**
- 4 conditions × w_R (5 values) × w_D (3) × dog speed (3) × stuck rate (5) × escort distance (2) × visibility values × 30–50 worlds adds up to tens of thousands of seasons.
- Running a 98.3% test at every point also creates a multiple-comparison problem.
- Plan for one-at-a-time sweeps around a central case, or a space-filling design, and time one season early (M5).

## Smaller design issues

- **Hours arithmetic:** 1,900 h ÷ 490 h per transect pass is about 3.9 passes of pure searching. §2.150 says "~1.5 passes after travel", which would mean about 60% of hours go to overhead. Please check this: the budget decides how much room robots have to help.
- **Two numbers for one budget:** `Organization.season_budget_hours` and `Config.season_cost_limit` are both 1,900. They diverge once robots are added. Keep one.
- **Fast "no-path" model vs coverage curves:** both are still described (PLAN §3.6, §3.9, M10; DESIGN §2.60 vs §2.99). Decide whether the no-path model is still needed.
- **Reward vs metric:** the planner maximizes entropy reduction, but the agreed metric is Brier score. Offer expected Brier reduction as a reward option.
- **`Report.flag_id`** holds either a flag ID or a dog's report ID. Use two fields.
- **Read rights:** Visit says "own team, today", while Report and Flag say "own team".
- **Dog setup time:** in the day diagram, the escort walks transects while the dog is still being set up, but setup needs the escort present. Say who pays for setup time.
- **Track interval:** track points every 5 s (PLAN §3.6) don't fit a 1-minute clock without interpolation.
- **Cell-size experiment:** 10/30/100 m interacts with the 8 m GPS error and the 150 m (5×5) blocks. Either re-tune those or drop it from v1.
- **Dead rules:** ≤2 robots per human, ≤5 robots in total, and multi-organization wording are irrelevant with 1 dog and 1 organization. They clutter the Team description and R6.
- **SPEC §4:** the first strategy table (meander, edge following, robot sweep, lawnmower) sits next to the real v1 table and confuses it. Move it to "later".
- **Land cover:** MLCCS was mapped 2001–07, in a suburb that has grown a lot since. That's fine for synthetic truth, but real data will need a newer layer.
- **Record format:** your proposal figure names Darwin Core + Humboldt. Since the records double as the phone app's data spec, map Visit → Event and Report → Occurrence now.

## Stale or contradictory text

- **PLAN §4** (marked as updated Dec 29) still says:
  - robot battery 2×90 min (now 120, §2.121);
  - robot within 500 m of its human (now "in view", §2.125);
  - "planner: look-ahead on" (H-T1 runs on the greedy planner);
  - reclassified land cover "proposed" (decided in §2.47).
- **PLAN §3.4, §3.6, §3.9:** 16 workers in 4 organizations with 2,700 h each; robot sight radius 5 m and GPS error 3 m; one report per patch (replaced by one per cell, §2.130); "12,870 crews". §3 is on hold, but §3.8–3.9 are the only description of the estimator and planner algorithms, so people will read them.
- **DESIGN §3** ρPOMDP table: still 16 humans and 2 robots, marked "to update" since Dec 17.
- **DESIGN §2.145** (hidden attributes start with `true_`; `Path.true_points`) was overridden by §2.161 but isn't marked as revised.
- **DESIGN §1** experiments table: "k robots", although robot counts are now fixed at 1.
- **SPEC** points to "Figure 3" in `overview.html`, which shows the old design.
- **simulation/README** lists only the parcels source.
- **Bigger picture:** DESIGN.md is 180 KB, with 172 decisions revised on top of each other. A single current-defaults table (essentially a draft `default.yaml`) would make it much easier to know what's true today.

## Proposal, beyond the hypotheses

- **Not yet on the F20 mismatch list:**
  - the robot as a "characterized" reference with a tight prior, both in the text and the figure;
  - natural-language observations;
  - the Darwin Core schema.
- **Reversed logic:** "ground truth … is never known because the belief map is probabilistic". It's the other way round.
- **The tuple:** a ρPOMDP has no cost-constraint element C. With C it's a constrained POMDP; name it and cite it.
- **SQ1 wording** says "estimated … be estimated".
- **Small fixes:** "Even a 2022 study" cites a paper dated 2023, and "buildings, and overpasses" has a stray comma.

Want me to add these to DESIGN §6 as new F-questions, two at a time like the others, or save this review as a doc?