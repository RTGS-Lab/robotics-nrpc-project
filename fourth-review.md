# Review of the v1 simulation design (fourth review)

Dec 30, 2026 · @A

Five modelling problems would bias the SQ1 and H-T1 results and should be fixed before M0. The rest are framing, hygiene and proposal items.

## Scope

Reviewed: the proposal (`main.tex`, the figure and the bib), `CLAUDE.md`, `FEEDBACK.md`, `NOTES-FOR-ALEC.md`, all of `SPEC.md`, `PLAN.md` and `DESIGN.md` (§2.1–196, §3, §4, §6), and the script that builds `system.html`. The large data files were not opened.

Three earlier reviews have already been worked through. Anything they raised that has since been decided is left out; everything below is new, or was decided but never carried through.

## Problems that would change the results

### 1. Calibration visits walk the same lines, so their misses repeat

§2.128 has a calibration visit repeat the first visit’s lines. A patch that was out of sight on the first pass is then out of sight again, but the estimator treats the two visits as independent.

A rough Monte Carlo with the design’s patch sizes and 20 m lines gives how often an occupied cell gets no report from either of two visits:

| Observer | Same lines | Lines shifted 10 m | Estimator assumes |
| --- | --- | --- | --- |
| Human (5 m sight) | 0.125 | 0.088 | 0.090 |
| Dog (3 m sight) | 0.182 | 0.121 | 0.120 |

Shifted passes are fine. Repeated lines produce 40–50% more double misses than the model expects, which biases the very overlap SQ1 depends on.

- **Fix:** shift the lines for calibration visits too. Overlap only needs to be at the level of the 30 m cell.
- **Alternative:** compute the chance that every visit misses jointly, from where the tracks actually ran.

### 2. The estimator’s coverage comes from the wrong size distribution

By default `patch_size_assumption` is the patch-size distribution. But a randomly chosen occupied cell is more likely to hold a large patch, because large patches occupy several cells. Some cells also hold several patches.

- Chance a patch came within sight: 0.84 averaged per patch vs about 0.93 per occupied cell for humans; 0.72 vs 0.87 for the dog.
- So the learned d would come out roughly 10% too high for humans and 20% too high for the dog, even with both mismatch switches off. This is the dog’s d = 1.05 bias again; §2.157 only partly fixes it.
- **Fix:** build a coverage lookup table by simulation from the world generator, per preset and sight radius.
- **Related gap:** the “effective rate” that H-SQ1a is scored against (§2.50) was never redefined after §2.136 changed what d means, so H-SQ1a has no exact target.

### 3. GPS error is handled for reports but not for tracks

Coverage and the share of ground looked at come from the recorded track, which carries 8 m of error against a 5 m sight radius.

- Error simulated as independent per fix makes the track jittery and overstates coverage. Real phone error drifts slowly, which shifts the whole track instead.
- **Fix:** specify how the error behaves over time, and spread coverage by it the way §2.129 spreads reports.

### 4. M6 has no way to control how much humans overlap

H-SQ1a and M6 both say “vary overlap”, but only the dog has a `calibration_share`. §2.188 notes that at λ = 1 the planner almost never picks calibration visits, and §2.174 shows that cells searched by only two observers can’t separate d from f.

- **Fix:** add a human calibration share, or a minimum number of observers per cell, for M0.5, M6 and H-SQ1a.

### 5. The robot’s case as a reference can’t show up

The main argument for a robot reference (DESIGN Q11c) is that its errors are independent of the humans’ while humans share blind spots. But simulated human errors are independent, and `difficulty` affects every observer equally, dog included. H-SQ1c is therefore close to settled in advance: the dog behaves like one more observer.

- **Fix:** add a “shared human blind spot” setting: a separate difficulty for humans and for the dog with a settable correlation, or look-alikes that fool humans only.

## Framing and how useful the results will be

### 6. The dog’s H-T1 result is mostly settled by arithmetic already

§2.187 estimates the dog at about 0.7× a person per cost-hour, breaking even below about 15% time loss. Running hundreds of seasons mostly confirms that.

- **Suggestion:** put an analytic break-even table first, and use the simulation for what arithmetic can’t capture: the dog’s value for calibration, and steering people to the right spots.

### 7. The drone result will partly reflect Eden Prairie’s rules

About 23% of public land is no-fly, and about 16% belongs to owners with no drone flights, including the refuge and Three Rivers.

- That land probably carries a large share of the priority weight: federal land has a median suitability of 36.8. Worth checking.
- **Suggestion:** also report the drone’s gain on land it can fly, or run once with the restrictions off. That separates “the drone doesn’t help” from “the drone isn’t allowed where it matters”.

### 8. The 5 m sight radius is the most important unchecked number

It sets the “50% looked at” figure, the value of 10 m lines, the dog vs human comparison and the drone’s advantage. Yet it is varied only in the “slightly wrong” case (4 vs 5 m). A thicket several metres tall is visible from much farther than 5 m.

- **Suggestion:** sweep it (for example 5, 10 and 15 m), or tie it to patch size.

### 9. The budget means very small daily crews

1,900 h over 35 weeks is about 54 h a week, or about 7 person-days. A greedy planner with a weekly cap will likely spend it all by Monday or Tuesday.

- The team rules and the `sequence` setting will rarely matter.
- With 1 drone and 1 dog, “+ both” ties up two people, leaving few or none free to search.
- **Decide** whether you want a daily spread, and expect these patterns in the output.

## Smaller issues and document hygiene

- **SPEC §7.3 is out of date.** The Mermaid diagram still says “own team, today only”, which contradicts §2.176. `system.html` was fixed, but the diagram source wasn’t. The `A (own team, today)` read entries on `Visit` deserve a second look too.
- **PLAN §3 and §6 describe the old design** inside the build plan: 16 workers, d\_R 0.90, f 0.05, robot GPS 3 m, 2 × 90 min batteries, M11 whole county. Mark them clearly or remove them before M0.
- **Estimator math:** when it goes into SPEC, the hidden “effectively searched” flag e in PLAN §3.8 must differ by state. It uses a (patch in sight) when the cell is occupied and g (ground looked at) when it’s empty, but the formula uses one e for both.
- **Habitat weights:** one β per `C_NUM` code, learned from sparse surveys, has too many unknowns. Group the codes into the roughly 15 rows of the L1 table, or use a shared prior across codes.
- **Report positions:** say whether a report is placed at the patch or at the observer. The phone app logs where the person stands, up to 5 m from the patch on top of the GPS error.
- **Scope:** v1 still includes the drone (M9) and look-ahead (M10). Draw a “thesis-complete” line at M8 and treat the rest as stretch goals.

## Proposal items not yet in NOTES-FOR-ALEC or F20

- The Approach section gives two reasons the map is probabilistic but leaves out false positives, which are the core of SQ1.
- Line 26 cites MacKenzie 2002 for “can’t survey the whole extent, so underestimates”. That paper is about imperfect detection at surveyed sites, not unsurveyed land. The citation on line 28 fits.
- In the main research question, the uncertainty is about the species distribution, not about “the process of … surveillance and management”.
- Notation: k is both the index in d\_k and the number of robots, and θ uses i.
- Grammar:
  - “decisions … is based” → “are based”
  - “prior work … have focused” → “has focused”
  - “acknowledges that this is known in advance” → “assumes it is known in advance”
- The figure lists LiDAR and satellite imagery as priors, but the design uses only MLCCS land cover and the visibility windows. A candidate for the F20 list.

## About the Monte Carlo figures

The numbers in points 1 and 2 come from a rough check. It places patch centres uniformly between transect lines, with diameters lognormal (median 8 m, 90th percentile 35 m) and detection 0.75. It weights each patch by about how many 30 m cells it touches instead of modelling each cell exactly. Treat the figures as sizes of the effect, not exact values. No project files were edited.
