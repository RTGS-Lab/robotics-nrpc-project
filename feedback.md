I'll unpack the project and review the proposal, design docs, diagrams and sample data against each other, then give you a prioritized list of issues.

The design docs are read. Next are the diagrams and the data, checked against what the docs claim.

The structure is sound: truth and method are kept apart, every hypothesis states whether it can be tested, and most worked numbers I rechecked hold. But some default values would decide your main results before you run anything. I'd fix items 1–6 first; I checked the numbers against your data or with small test simulations.

## Fix before building

**1. The crew is far too big for the pilot area.**
- You have about 10,700 worker-hours, sized before the pilot shrank to public land in Eden Prairie. That land is 1,768 ha, and one 20 m transect pass takes about 490 hours.
- After travel and slow terrain, humans alone could cover everything roughly 5–14 times.
- In a simplified test (no GPS error), map error (Brier) fell from 0.16 with no surveys to about 0.003 after 10 passes. An 11th pass gained only 0.0008, and that gain is your "10% more hours" bar for H-T1.
- With a near-perfect map, robots have nothing left to improve.
- "Current practice" never revisits a site, so it would run out of land within weeks. H-SQ3 would then win automatically.
- **Fix:** size effort for about 1–2 passes (roughly 1,300–2,500 hours) and sweep it. Keep some overlap: with a single pass, worker detection rates were off by 0.18 on average, against 0.04 with two.

**2. The robot dog loses by arithmetic.** This table shows effective area searched per unit cost, using your defaults. It leaves out any value from steering humans.

| Setup | Compared with one human |
|---|---|
| Dog in view, parallel, forest | 0.65× |
| Dog in view, scouting, forest | 0.34× |
| Dog alone (500 m), forest | 0.58× |
| Drone, leaf-on forest | 0.35× |
| Drone, leaf-off forest | 2.1× |
| Drone, open grassland | 3.1× |

- The main causes are the escort's time and the guessed rate of 10 stuck events per km.
- A faster dog can't help in the parallel role, because the pair moves at the slower one's pace.
- The scout-versus-parallel test is also confounded: a scouting dog's escort doesn't search, so scouting can lose for that reason alone.

**3. Some rules favor one team type.**
- Weather stops the dog but never the drone or the humans.
- Drones always get the leaf-off benefit, while the matching human benefit is off by default.

**4. "Equal cost" has no mechanism.** The formula exists, but no object holds a total cost limit, and `season_budget_hours` counts only human hours. The number of drones and the planner used for H-T1 are also never stated.

**5. The estimator is tested on a world that matches its own assumptions.**
- Every patch is equally easy to find, so H-SQ1a will probably pass. Real patches hidden by undergrowth are missed by everyone.
- When I added moderate shared difficulty, detection rates came out 0.06–0.12 too high and prevalence fell from 20% to 16–18%.
- A field test with known truth also found that occupancy estimates became biased when detection varied for unexplained reasons.
- Your proposal's novelty is error rates that vary over space and time, but v1 holds them constant. I'd move one varying-difficulty test into v1.

**6. The 8 m "typical patch" correction breaks the dog's estimate.** About half of occupied cells belong to patches over 30 m, which are easier to pass within sight of. The dog's learned detection rate would come out near 1.04 instead of 0.90. The human estimate happens to be fine.

**7. H-SQ3 needs a better baseline.**
- With perfect detection (d = 1, f = 0), one report followed by one miss has zero probability under either answer, so the update fails.
- It is also a weak opponent. Add a planner that assumes one shared error rate for all workers, since that tests whether *individual* reliability matters.

## Contradictions and gaps in the spec

- **Hidden truth sits on public objects.** `AccessUnit.true_patches`, `Cell.true_occupied` and `FieldAgent.true_d` are reachable by the planner, and an import test won't catch that. Keep truth only in `World`, looked up by ID.
- **Nothing records how a site is split.** Two humans on the same preset would get the same path. `resume_points` has the same problem, with one position per preset.
- **The dog's role isn't a field.** Scout, parallel or calibration appears only in the notes on `sequence`, yet H-T1 and the repeat-lines rule depend on it.
- **Pilot and escort rules clash.** A pilot may escort a dog while flying, but the dog must stay within 30 m in forest and move as a pair with its escort.
- **`footprint` is on `Flag`, not `Visit`.** A flight with no flags therefore records no footprint, though you count it as evidence of absence.
- **`search_complete` is misleading.** It is the absence entry, even for partial visits. `absence_declared` would be clearer.
- **A 5-day horizon can't "save sites for fall",** as DESIGN §2.63 suggests.
- **SPEC §8.3, Case A is wrong.** A 20 ha flight takes about 62 minutes with setup and a battery swap, not 30. Even as written, the steps use all 6 hours, so there is no "spare time".

## Data corrections

- **Area:** Eden Prairie's parcels cover about 67 km², not 93. Overlapping parcels inflate the sum by 38%.
- **Ownership:** keyword matching picks up private land. "Hennepin" matches at least 50 homeowners' association parcels, and "school" matches a 23 ha private school.
- **Airport:** the Metropolitan Airports Commission owns about 330 ha. Exclude it explicitly.
- **Airspace:** Flying Cloud's controlled airspace currently reaches 4 miles out, and a pending proposal would make it 5. That already covers 84–96% of your allowed land, depending on the type of mile, so authorization is the normal case.
- **Drone visibility:** you said you had no source.
  - A 30 m-altitude study of another invasive plant found every plant where the canopy was over 40% open and none where it was under 10%. Detection also dropped with altitude, which v1 ignores.
  - A drone study of buckthorn in shadowed forest reached 49.5% accuracy at best.

## Scope and documents

- **Run H-T1 on the greedy planner.** Your cost and speed sweeps alone come to about 7,200 seasons. At one minute of look-ahead per simulated day, that is about six weeks on your laptop. Look-ahead supports only a secondary hypothesis, so build it last.
- **Split H-T1.** "Teams do better" and "because robots scan first" need separate tests.
- **Shorten `DESIGN.md`.** Decisions 42–148 sit after the discussion log, and replaced decisions are mixed in with current ones. Keep one page of current decisions and archive the rest.
- **Proposal items missing from your mismatch list:**
  - The state covers only presence, though the text promises density and treatment stage.
  - θ covers only field workers, not robots.
  - `w` means both a worker and a location.