# System specification: agents, objects and hypotheses (forward approach)

Status: **draft, started 2026-12-17 (session 5); updated 2026-12-29 (session 10).** Decided items are marked *(decided)* and cite `DESIGN.md` §2; the rest is a draft until the user reviews it (step D4, §9). The questions F1–F36 (`DESIGN.md` §6) are all answered except **F29** (build order, step D6); F37–F46, raised during the D2 review, are answered; of F49–F51, raised while drawing the diagrams (step D4), only F51 is open. No code. This file is specification only.

**Why this file exists.** On 2026-12-17 the design was reopened (DESIGN §2.68–76) and is now being rebuilt **forwards**. The old plan started from the goal (planner and estimator) and worked back to the workers. The new approach goes the other way:
1. define each **agent type** and what it can sense and do;
2. define the **objects** they act on (parcels, patches, plans, records…);
3. give every object's properties a **getter/setter contract**: who may read each property and who may write it;
4. derive **requirements** from those contracts;
5. draw how everything is **composed and related**;
6. state the **hypotheses** and how the simulation can, or cannot, test them;
7. only then re-derive the components and milestones in `PLAN.md`.

How to read the access tables: see §3.1. The diagrams are Mermaid (text in this file, rendered by GitHub and VS Code). A polished HTML version comes once the model settles (DESIGN §2.73).

---

## 1. Vocabulary

| Term | Meaning here |
|---|---|
| **Agent** | Something that **decides or acts over time**: the planner and the field agents (humans, drones, robot dogs). |
| **Field agent** | An agent with a body in the world: it travels, and once **on site** it can sense and act. |
| **Object** | Passive data that agents read or change: parcels, patches, plans, records, the belief map. |
| **Component** | Machinery that isn't an agent in the story but does work: the field engine, the estimator, travel, metrics. |
| **Site** | One **access unit** (a parcel, merged stacked condo parcels (DESIGN §2.48), or a sub-unit of a large parcel (§2.97)) as the destination of a site task. |
| **Site task** | One team's assignment at one site: arrival, time budget, who does what, and the **sampling strategy** for each agent. |
| **Sampling strategy** | *How* an agent searches a site: transects, random exploration, hotspot-directed… (§4). Chosen by the planner *(decided, §2.68)*. |
| **Team condition** | The experimental setting for team makeup, four conditions in a 2 × 2 design: humans only, humans + drone, humans + robot dog, humans + drone + robot dog (§2.69, §2.75). Called *condition* in this file so it isn't confused with herbicide *treatment* (an action, §5) *(decided, §2.116)*. |
| **Truth** | Everything the world generator creates and nobody in the field or the planner can see: patch polygons, true error rates, the reclassified land cover. |

---

## 2. Catalog (draft)

### 2.1 Agents

| Agent | Role | Decides | Notes |
|---|---|---|---|
| **Planner** | Allocates crews, equipment and strategies to sites, once per day (§2.61). | Who works; teams; which sites, in which order; time per site; strategy per agent per site; which of the run's available equipment to use where *(decided, §2.108)*. | Reads only public layers, the belief, observer posteriors and resources. Greedy + look-ahead (DESIGN §2.60). |
| **HumanWorker** | Main sensor; future actuator (management actions such as spraying or cutting, off in v1, §2.82). | On site only: simple **reaction rules** (§2.72), e.g. visit flagged hotspots first, then resume its strategy. | Hidden true (d, f). Can pilot a drone (F11) and escorts robot dogs (§2.9). |
| **Drone (UAV)** | Aerial pre-scan: flags likely hotspots ahead of humans (§2.69). | Follows its flight plan; no on-site decisions in the draft. | **New in v1** (revises §2.2). Detection = base rate × visibility(land cover, date) *(decided, §2.88)*. Needs a pilot within line of sight (F11). |
| **RobotDog (quadruped)** | Ground scan under canopy, in one of three roles per site task: scout, parallel searcher or calibration overlap *(decided, §2.87)*. | Simple rules: follow its strategy; flag. | Existing robot parameters (DESIGN §2.29); must stay in view of its human by default; 500 m is the compared setting (§2.125). |

Not agents *(decided, §2.80)*:
- **Organization** is an object (budget, workers, depot). In v1 it makes no decisions; later it could set availability or jurisdiction.
- The **Estimator** is a component. It turns records into belief and must be usable with real data, so it's kept apart from the planner.

### 2.2 Objects

| Object | What it is | Composed of / linked to |
|---|---|---|
| **StudyArea** | The clipped area (Eden Prairie in the pilot, §2.70). | Owns AccessUnits, the Grid, LandCover, Depots, RoadNetwork. |
| **AccessUnit (site)** | A parcel, merged stacked condo parcels, or a ~4 ha sub-unit of a parcel over 10 ha (§2.97–98). | Lists PIDs; overlaps many Cells (with an area fraction); snaps to one road node. |
| **Cell** | 30 m belief cell (§2.18). | Belongs to one Block; overlaps one or more AccessUnits. |
| **Block** | 150 m smoothing block (§2.56). | Groups 5 × 5 Cells. |
| **LandCoverPolygon** | MLCCS polygon (`C_NUM`). | Public version vs truth version (10% reclassified, §2.47). |
| **Depot** | Daily start and end point of an organization. | Belongs to an Organization. |
| **Organization** | Employer with a season budget (§2.37). | Has HumanWorkers, a Depot and a Budget; owns equipment later (§2.40). |
| **EquipmentPool** | Drones and robot dogs available on a day. | Shared pool in v1 (§2.40); per-organization later. |
| **World (truth)** | Hidden ground truth for one run. | Owns Patches, the truth land cover and (optionally) the look-alike layer. |
| **Patch** | One buckthorn patch polygon (§2.39). | Belongs to World; lies in one or more Cells and AccessUnits. |
| **SamplingStrategy** | Pluggable rule that turns (site, agent, time budget, inputs) into a **planned path** (§4). | Referenced by an AgentTask. |
| **DayPlan** | The planner's output for one day. | Owns Teams; each Team owns an ordered list of SiteTasks. |
| **Team** | Humans + equipment working together that day. | Members: HumanWorkers, Drones, RobotDogs; checked against team rules (§2.9). |
| **SiteTask** | One team at one site. | Owns AgentTasks (one per member: strategy, start offset, time budget), plus the order between them (e.g. drone first). |
| **Path** | Planned path → actual path (truth) → recorded track (with GPS error). | Produced by the field engine for one AgentTask. |
| **Observation records** | Visit, TrackPoint, Report, Flag, Absence (the real-data interface, PLAN §3.7). | Written once, never edited (R4). |
| **Belief** | P(buckthorn in cell), habitat weights β, block levels. | Written only by the Estimator. |
| **ObserverPosterior** | Beta posteriors for one observer's (d, f), including drones and robot dogs. | One per observer. |
| **Calendar, Weather, TravelModel, Config, RandomStreams** | Settings and shared services. | Read-only during a run. |

---

## 3. Properties and access (the getter/setter contract)

### 3.1 How to read the tables

Each property lists **who may read it** (has a getter) and **who may write it** (has a setter). Roles:

| Code | Role |
|---|---|
| **C** | Configuration and preprocessing: set once before the run starts, then read-only. |
| **W** | World generator (creates the truth). |
| **F** | Field engine: simulates what physically happens (movement, what is in sight, detection draws). The only runtime part that reads truth. |
| **A** | The agent's own on-site reaction rules. They see only what the agent and its team have sensed today, never truth. |
| **P** | Planner. |
| **E** | Estimator. |
| **M** | Metrics and logging (reads everything, writes nothing back into the simulation). |
| **all** | Everyone. |

"Hidden" means truth: readable only by **F** and **M**. The tables are drafts; types and units are placeholders.

### 3.2 AccessUnit (site)

| Property | Type / units | Read | Write | Notes |
|---|---|---|---|---|
| id, pids, parent_parcel | str, list[str], str or none | all | C | Stacked condos merged (§2.48). Parcels over 10 ha are split into ~4 ha sub-units that keep the parent's access permission (§2.97), by a pluggable rule list: major roads and water first, land-cover edges second, then a 210 m grid, then sliver merging (§2.98). |
| geometry, area, habitable_area | polygon, m², m² | all | C | Habitable = 1 − impervious share (L1). |
| owner_category | enum | all | C | Derived; no names (privacy rule). |
| suitability, has_score | float, bool | all | C | Priority only (§2.13). |
| landcover_fractions | dict[C_NUM → share] | P, E, A, F, M | C | Public MLCCS version. |
| access_node | road-node id | P, F | C | §2.33. |
| access_permission | enum (allowed / not allowed; later: with permission) | P, F, M | C | *(decided, §2.77)* no private residential land in v1; it's a candidate filter (setting). *(decided, §2.106)* Default: **public owners only** (city, county, park district, state, federal, Metropolitan Council, school district, watershed district); the allowed owner categories and tax classes are an editable list in config. Drones don't fly over land that isn't allowed (setting). |
| airspace | free / authorization needed / no-fly | P, F | C | *(decided, §2.78)* needed because Flying Cloud Airport is in Eden Prairie. *(decided, §2.103)* From the FAA UAS Facility Map ceiling in the unit: no restriction = free; ceiling ≥ 100 ft = allowed after a fixed authorization delay (setting, 0 days in v1); 0 ft = no-fly in v1 (later: allowed after a long delay). |
| visit_history | list[visit ids] | P, E, M | F (append) | Public record of who searched when. |
| resume_point (per preset) | position along the planned path | P, F | F | Where the last visit stopped; the next visit resumes there (§2.97, a setting). Once the unit is finished, the next pass is shifted by half the line spacing, except for calibration visits, which repeat the same lines *(decided, §2.128)*. |
| patches | list[Patch] | **hidden** (F, M) | W | Truth. |

### 3.3 Cell and Block

| Property | Type | Read | Write | Notes |
|---|---|---|---|---|
| id, geometry, block_id | | all | C | |
| landcover_fractions | dict | P, E, F, M | C | Public version. |
| overlap with AccessUnits | list[(unit, fraction)] | all | C | The only link between the two spatial layers (§2.3). *(decided, §2.81)* Cells stay whole 30 m squares and are not clipped at parcel boundaries. |
| truly_occupied | bool | **hidden** (F, M) | W (derived) | The cell holds the largest part of a patch, or at least 25 m² of it (a setting) *(decided, §2.130)*. |
| belief p(z = 1) | float | P, M | E | On-site rules may **not** read the belief *(decided, §2.91)*. |

### 3.4 Patch (truth)

| Property | Type | Read | Write | Notes |
|---|---|---|---|---|
| id, geometry, diameter, species | polygon, m, str | F, M | W | |
| density (later) | stems/m² | F, M | W | |
| visible_from_above(date) | probability | F, M | W, C | From the visibility table of the patch's land-cover class and the date *(decided, §2.88)*; patch size also matters only if the size-dependent switch is on (off in v1, §2.89). |

### 3.5 Field agents: shared properties (FieldAgent)

| Property | Type | Read | Write | Notes |
|---|---|---|---|---|
| id, agent_type, organization | | all | C | Type is declared in config, not hard-coded (R9). |
| home_depot | Depot | P, F | C | Robots and drones: pool at any depot (§2.40). |
| status | enum: AT_DEPOT, TRAVELING, ON_SITE, IDLE, CHARGING, DONE | P (morning snapshot), F, A, M | F | Gate for every on-site action (R2). |
| true_position | point | **F, M** | F | The true location. |
| recorded_position | point | E, M, A | F | True position + GPS error. |
| current_site | AccessUnit or none | F, A, M | F | Set on arrival, cleared on exit. |
| movement | speed (m/s), terrain access, speed factors per land cover | P, F | C | Known to the planner (§2.29). |
| sensor_true | (d, f), sight radius or footprint, size-class noise | **hidden** (F, M) | W | Drawn per agent per run (§2.44). The true sight radius equals the known nominal one in v1; a setting lets it differ *(decided, §2.132)*. |
| sensor_nominal_known | operating parameters, nominal sight radius (human 5 m, dog 3 m) | P, E | C | What the system is allowed to know *(sight radius decided, §2.132)*. |
| energy | battery minutes left (robot, drone); hours left in workday (human) | P (plan), F, A, M | F | |
| reaction_rules | pluggable on-site policy | F | C | §2.72. Inputs: only what the team sensed today plus public land cover, never the belief (§2.91). Which presets react to flags: a setting with three levels, preset only (default) / nearby flags / all flags *(decided, §2.93)*. |
| hours_used_today | h | P, M | F | Counts against the organization's budget. |

### 3.6 Type-specific properties

**HumanWorker**

| Property | Read | Write | Notes |
|---|---|---|---|
| d_i, f_i (true) | F, M | W | Hidden (§2.10, §2.44). |
| gps_sd (8 m) | F, E (as accuracy field), M | C | |
| straying, wander | F | C | Behavior component. |
| compliance | F, M | C | Share of visits on which the worker follows the assigned strategy; otherwise Random exploration. Default 100%, a setting *(decided, §2.115)*. |
| can_pilot_drone | P, F | C | Part 107 certificate; default one certified pilot per organization (4 of 16), a setting *(decided, §2.103)*. Pilot hours count against the organization's budget. |
| can_manage (later) | set of management action types, P, F | C | Which management actions this worker may do (e.g. herbicide needs a license); empty in v1 (§2.82). |

**Drone**

| Property | Read | Write | Notes |
|---|---|---|---|
| altitude, footprint width, line spacing, ground speed | P, F | C | Placeholders, editable (§2.102): 30 m, ~50 m footprint, ~16 m spacing (70% side overlap), 5 m/s. Altitude does not affect detection in v1 (§2.88). |
| flight time per battery, batteries per day, swap time, setup, teardown, line-of-sight range | P, F | C | *(decided, §2.102)* Placeholders, all editable in config: 25 min usable per battery, 6 batteries/day, 5 min swap, 10 min setup, 5 min teardown, 500 m line of sight. |
| true detection model: d_D = base rate × visibility(`C_NUM`, date); f_D per area flown | F, M | W, C | *(decided, §2.88)* Base rate and f_D hidden. The visibility table (leaf-on / leaf-off value per class) and leaf-off dates are editable config; all values placeholders. The estimator knows the table's **shape** and learns base rate and f_D (switch: ignore the shape). |
| output form | hotspot points with confidence, or cell yes/no | all | C | Flags are evidence for the estimator by default (*decided*, §2.83). |
| pilot_required, line_of_sight range | P, F | C | Rule R7. The pilot is named per site task in `AgentTask.supervisor` (§3.8, §2.143). |

**RobotDog**

| Property | Read | Write | Notes |
|---|---|---|---|
| profile | all | C | Which dog model the run uses; all values below come from it. v1 example: **Unitree Go2 EDU Plus**; another model is another profile, no code changes *(decided, §2.120)*. |
| d_R, f_R (true) | F, M | W | Placeholder 0.90 / 0.02 (§2.29); not in any spec sheet. |
| battery 2 × 120 min *(decided, §2.121)*, swap 10 min, setup 15 min, speed 0.5 m/s, no open water | P, F | C | §2.29. Speed equals the human default, so it is **swept** in H-T1 (e.g. 0.5 / 1.0 / 1.5 m/s) *(decided, §2.87)*. |
| weather_limits | P, F | C | *(decided, §2.126)* Go2: daily high 5–35 °C, precipitation < 1 mm; no work outside them; a switch turns this off. The planner knows today's status each morning and only monthly averages for later days *(decided, §2.133)*. |
| sight radius 3 m | P, E, F | C | *(decided, §2.134)* Known nominal value; the true value equals it in v1 (§2.132). |
| gps_sd (8 m) | F, E (as accuracy field), M | C | Same as humans; 3 m is a tested value *(decided, §2.139)*. The estimator uses it (§2.129). |
| stuck_rate(land cover), time cost per event | P, F | C | *(decided, §2.122)* The dog can get stuck, at a rate per km that depends on land cover; costs dog time and sometimes escort time. Placeholder values in §2.124; whether the planner knows the rates is a draft. |
| max_distance(land cover) to its escort | P, F | C | The escort is named per site task in `AgentTask.supervisor` (§3.8, §2.143). *(decided, §2.125)* Default in view: 100 m open, 30 m forest and shrub; compared with 500 m ("works alone"). |

### 3.7 Organization, EquipmentPool

| Property | Read | Write | Notes |
|---|---|---|---|
| workers, depot | all | C | 4 × 4 (§2.40). |
| season_budget_hours, hours_used | P, M | C, F (used) | §2.37. |
| equipment (later) | P, F | C | Organization-owned robots or drones later. |
| available today (pool) | P, F | C / F | Robots and drones in use or charging. |

### 3.8 Plans: DayPlan, Team, SiteTask, AgentTask, SamplingStrategy

| Object.Property | Read | Write | Notes |
|---|---|---|---|
| DayPlan.date, teams | F, M (P owns) | P | Fixed once issued; no re-planning within the day (§2.61, R5). |
| Team.members, condition | F, M | P | Must pass the team-rule validator (R6). Drone rules *(decided, §2.101)*: at most 1 drone per team in v1 (setting); with more drones later, at least as many humans as drones; the pilot doesn't search while flying; a pilot may escort a dog at the same time; drones don't count toward the ground-robot limits. |
| SiteTask.site, arrival, time_budget, order | F, M | P | |
| SiteTask.sequence | F, A | P | e.g. "drone flies first, then humans check its flags". *(decided, §2.142)* While the drone flies, the other humans start on Transects 20 m and switch to the flags when they arrive (setting: wait instead). Flags arrive when the drone lands, plus a processing delay (setting, 0 min). A site task may also be **drone-only** (pilot + drone, Grid survey, no ground search) on any day; the `drone_use` setting can restrict the planner to one kind *(decided, §2.100)*. Also sets the robot dog's role: dog first (scout), same time on a separate part (parallel), or on ground a human covered (calibration) *(decided, §2.87)*. |
| AgentTask.strategy, strategy_params | F, A | P | Picked from the configured strategy menu (R12). |
| AgentTask.supervisor | F, A | P | Drone and dog tasks only: the human who pilots or escorts it at this site; can change between sites *(decided, §2.143)*. A pilot must have `can_pilot_drone`; the pilot's own search task starts after landing. |
| SamplingStrategy.planned_path(site, agent, time, inputs) | F, P (fast model) | none (pure function) | §4. |

### 3.9 Observation records (append-only)

| Record | Fields | Read | Write |
|---|---|---|---|
| Visit | visit_id, observer_id, date, start, end, site, species_searched, search_complete, **strategy** (new) | E, P, A (own team, today), M | F (or the real-data adapter) |
| TrackPoint | visit_id, time, x, y, gps_accuracy | E, M | F |
| Report | visit_id, time, x, y, gps_accuracy (a fixed value per observer type in v1, §2.138), species, present, size_class, confidence, **flag_id** (new, optional: set when the report is a check of a flag, present yes or no, §2.91) | E, P, A (own team), M | F |
| Flag (new) | observer_id, x, y (position error sd 3 m, §2.94), confidence (recorded; v1 uses it only to order flags, §2.96), footprint | E (unless the guidance-only switch is on), P, A (own team), M | F | Drone or dog hotspot. *(decided, §2.83)* An observation for the estimator by default, with the flagging observer's reliability learned like a human's; a switch makes flags guidance only. A flag is evidence of at least one patch in the cell containing its point (§2.94). A drone flight also writes a Visit, its footprint as coverage and an explicit absence entry, so no flag = evidence of absence (switch, §2.95). |

### 3.10 Belief and posteriors

| Property | Read | Write |
|---|---|---|
| Belief: p per cell, β, block levels | P, M | E |
| ObserverPosterior: Beta(d), Beta(f) per observer | P, M | E |
| Belief samples, what-if copies | P | P (local copies only, §2.60) |

---

## 4. Sampling strategies (§2.68)

The planner chooses **how** each agent searches each site *(decided)*. Every strategy is a pluggable object with one job: produce a planned path from (site, agent type, time budget, inputs such as flags). The field engine then adds realistic deviations (obstacles, slower travel in dense cover, wander, straying) to give the actual path. That part is unchanged from PLAN §3.6.

Draft menu, as first proposed. *(decided, §2.84, §2.86)* v1 has **parallel lines (human transects, drone grid survey, dog transects), random exploration and hotspot-directed**; habitat-guided meander and edge following come later. "Drone lawnmower" was Claude's shorthand; the standard terms are *lawnmower pattern* or *boustrophedon path* (coverage path planning), or *grid mission* in drone apps. The v1 presets are in the table after this one.

| Strategy | Planned path | Good for | Parameters |
|---|---|---|---|
| **Parallel transects** (current default) | Back-and-forth lines along the long axis (the Figure 3 example in `diagrams/overview.html`) | Even coverage; measurable effort | spacing (20 m), orientation, start corner (see F2a: resume vs restart on revisits) |
| **Random exploration** | Correlated random walk inside the site | A baseline; resembles unstructured walking | step length, turning spread |
| **Habitat-guided meander** | Random walk biased toward likely habitat (public land cover, belief) | Spending time where buckthorn is likely | bias strength |
| **Edge following** | Walk forest and woodland edges first | Buckthorn concentrates along edges (DESIGN L1 note) | buffer width |
| **Hotspot-directed** | Visit flagged points (drone or dog), search a radius around each, then fall back to another strategy | The "scan first, then focus humans" idea behind H-T1 | search radius, order (nearest first / highest confidence first), fallback |
| **Drone lawnmower** | Flight lines spaced by camera footprint | Drone pre-scan | altitude, overlap |
| **Robot sweep** | Transects at robot spacing | Robot scan or calibration overlap | spacing |

**v1 strategies and presets** *(decided, §2.85–86; every value is an editable placeholder in config)*. Transects, the drone grid survey and the robot sweep have the same shape, so they share **one parallel-lines path generator** in code. The planner's menu and all results use the **separate preset names** below, so human, drone and dog movement stay distinct in outputs. Strategies are chosen **per agent**, except that **all humans on one team at one site share one preset**.

| Agent | Preset | Strategy | Settings |
|---|---|---|---|
| Human | Transects 20 m (default) | parallel lines | 20 m spacing; with a 5 m sight radius, 50% of the ground looked at |
| Human | Transects 10 m | parallel lines | 10 m spacing; 100% looked at, twice the time |
| Human | Random exploration | random walk | one preset (baseline) |
| Human | Hotspot-directed | hotspot-directed | flags nearest first, 15 m search radius each, then Transects 20 m for the remaining time; the radius must exceed flag position error (F12 follow-up) |
| Drone | Grid survey | parallel lines | one altitude, e.g. 30 m, 70% image side overlap; a second "high and fast" preset only if detection depends on altitude (F10) |
| Robot dog | Dog transects 20 m | parallel lines | as for humans, at the dog's speed and sensor range |
| Robot dog | Dog transects 10 m | parallel lines | 10 m spacing; with a 3 m sight radius, 60% of the ground looked at (30% at 20 m), twice the time *(decided, §2.135)* |
| Robot dog | Random exploration | random walk | as for humans |
| Robot dog | Dog hotspot-directed | hotspot-directed | visits drone flags nearest first, search radius each, then Dog transects 20 m; for the drone + dog condition *(decided, §2.87)* |

A strategy does **not** change a worker's d or f in v1; it changes only where the worker looks and how much ground is covered *(decided, §2.90; strategy-dependent detection and flag-primed false positives are later settings)*. The planner's fast internal model uses a **coverage curve per (unit, preset)**, computed once before the season from the planned path with land-cover speed factors and no random deviations; each morning it is combined with the current belief, posteriors, resume points and travel times. Random exploration averages a few walks; Hotspot-directed is estimated at planning time from expected flags. A test compares predicted with actual coverage *(decided, §2.99)*. Human crews follow their strategy by default (compliance setting, 100%) *(decided, §2.115)*.

---

## 5. Capabilities and actions

### 5.1 Capability matrix (draft)

| Capability | Human | Drone | RobotDog |
|---|---|---|---|
| Travel by road between sites | yes | carried by a human | carried by a human |
| Move within a site | walk, all habitable land | fly; ignores ground obstacles; no-fly zones | walk; no open water or deep wetland |
| Sense buckthorn | eyes, sight radius 5 m, understory | camera from above: base rate × visibility(land cover, date), good in leaf-off or open canopy, poor under leaf-on canopy (§2.88) | onboard sensor, sight radius 3 m (§2.134), understory |
| Report presence / explicit absence | yes | flags with confidence (F12) | reports like a human (visit, track, presence with confidence, explicit absence); its presence reports also act as flags for teammates *(decided, §2.92)* |
| Estimate size class | yes, noisy (§2.59) | maybe (crown area) | maybe |
| Pilot / escort | pilots drones if certified (§2.103); escorts robot dogs | needs a pilot | needs an escort in view (default) or within 500 m (§2.125) |
| Management actions (spray, cut, …) | **later** (§2.20, §2.82) | **no** in v1: spotting only. Spray drones are a possible future capability (§2.82) | no |

### 5.2 Actions with preconditions (derived from the getters)

Every on-site action requires `status == ON_SITE` and `true_position` inside `current_site` (R2): no action until the agent reaches a parcel (§2.73).

| Action | Who | Preconditions (read) | Effects (write) |
|---|---|---|---|
| travel_to(site) | team | status ∈ {AT_DEPOT, ON_SITE}; enough time left | status = TRAVELING → ON_SITE; time used |
| setup / teardown | drone, dog | on site; escort or pilot present | 15 min (dog); drone 10 min setup, 5 min teardown (§2.102) |
| execute(agent_task) | all | on site; battery > 0; escort or pilot within range (R7) | path, track, reports or flags; energy and hours used |
| flag(point, confidence) | drone, dog | sensing event | Flag record; visible to teammates' rules (A) |
| react(flags) | human (and dog, Dog hotspot-directed) | rules allow it (flag-reaction level, §2.93); check recorded as a Report with flag_id (§2.91) | reorder own path toward flags, within the AgentTask's time |
| report absence (end of visit) | human (dog?) | visit ending | explicit absence entry (§2.55) |
| swap battery | drone, dog | batteries left | time cost |
| manage(patch, action_type) | human (later) | action enabled in config; worker allowed to do it (`can_manage`, e.g. herbicide license); species; season | changes truth (patch removed, reduced or regrowing, per action type): needs a dynamic world (T ≠ identity). Action types are a pluggable list, e.g. spray herbicide, cut down plants; all **off in v1** (§2.82) |
| return_to_depot | team | end of plan or out of time | status = DONE |

---

## 6. Requirements (draft, derived from §3)

| # | Requirement | Comes from |
|---|---|---|
| R1 | Planner, Estimator and on-site rules never read hidden properties (truth). An automated import test enforces it (PLAN §1). | §3 Read columns |
| R2 | A field agent senses or acts only when on site and inside the site's geometry. | §2.73 |
| R3 | Only the field engine (or the real-data adapter) writes observation records. | §3.9 |
| R4 | Records are append-only: never edited after being written. New optional fields (e.g. density, height, treatment status) can be added later without breaking existing records *(decided, §2.117)*. | §3.9 |
| R5 | Only the planner writes plans; a DayPlan is fixed once issued. On-site rules may reorder an agent's path within its AgentTask but not change sites or teams. | §2.61, §2.72 |
| R6 | Every DayPlan passes a validator for team rules, budgets, battery, line of sight and no-fly zones before execution. Drone team rules: ≤ 1 drone per team in v1, humans ≥ drones, pilot doesn't search while flying, pilot may escort a dog, drones outside the ground-robot limits. | §2.9, §2.37, §2.101 |
| R7 | A robot dog stays within its maximum distance of its escort (in view by default, 500 m as the compared setting) and doesn't work on days outside its weather limits; a drone stays within line of sight of its pilot and respects the airspace layer. | §2.78, §2.125–126, F11 |
| R8 | Hours used are written by the field engine from what actually happened. The planner reads remaining budget. | §3.7 |
| R9 | Agent types, sampling strategies and team conditions are declared in config. A new type (e.g. a different drone) needs no changes to the planner or estimator beyond the capability interface. | Flexibility rule (CLAUDE.md) |
| R10 | The field engine can be replaced by a real-data adapter that writes the same records. | §2.26 |
| R11 | All randomness comes from named random streams; a seed reproduces a run. | PLAN §3.10 |
| R12 | The planner picks strategies only from the configured menu; each strategy is a pure function of its inputs. | §2.68 |
| R13 | Management actions (spraying, cutting, …) exist in the interface as a pluggable list of action types, but all are disabled in v1 (static world). v1 drones only spot. | §2.20, §2.82 |
| R14 | Metrics may read everything but write nothing back into the simulation. | §3.1 |
| R15 | The field engine advances in fixed time steps (default 1 minute, a setting). Detection is checked along the whole path covered in each step, and records keep exact times. The clock is separate from the rest of the code, so it can be replaced *(decided, §2.119)*. | F26 |
| R16 | Each run saves at least the final belief and the truth per cell, so that tests and cell-based metrics can change without rerunning (§8.4). | §2.110 |
| R17 | Every object's properties and their read/write roles are declared in one place, so a property can be added, removed or changed without touching unrelated code *(decided, §2.127)*. | Flexibility rule (CLAUDE.md) |

---

## 7. Diagrams (Mermaid, revised 2026-12-29, for review in step D4)

Four small diagrams instead of one large one: places and truth (7.1), agents and plans (7.2), who reads and writes what (7.3), and one day (7.4). They show the main objects and links only; the tables in §3 have every property.

Legend for 7.1 and 7.2: filled diamond = made of (the part doesn't exist without the whole); open diamond = groups things that exist on their own; hollow triangle = is a kind of; plain arrow = uses or points to; dashed arrow = derived link. `<<truth>>` = hidden from the planner, the estimator and the on-site rules (R1).

### 7.1 Places and truth

```mermaid
classDiagram
  direction TB

  class StudyArea {
    clip area, Eden Prairie
  }
  class AccessUnit {
    parcel, merged condos or ~4 ha sub-unit
    owner_category, access_permission
    airspace
    suitability, for priority only
    visit_history, resume_point
  }
  class Cell {
    30 m square, never clipped
    landcover_fractions
  }
  class Block {
    150 m, for smoothing
  }
  class LandCoverPolygon {
    MLCCS class, public version
  }
  class RoadNetwork
  class Depot
  class Organization {
    season_budget_hours
  }
  class World {
    <<truth>>
    land cover, 10% reclassified
  }
  class Patch {
    <<truth>>
    polygon, diameter, species
  }

  StudyArea *-- "many" AccessUnit
  StudyArea *-- "many" Cell
  StudyArea *-- "many" LandCoverPolygon
  StudyArea *-- RoadNetwork
  StudyArea *-- "many" Depot
  Block o-- "5 x 5" Cell
  AccessUnit "1..*" -- "1..*" Cell : overlap fraction
  AccessUnit --> RoadNetwork : nearest road node
  Organization --> "1" Depot : starts and ends days at
  World *-- "many" Patch
  Patch ..> Cell : makes occupied
```

### 7.2 Agents, equipment and plans

```mermaid
classDiagram
  direction TB

  class FieldAgent {
    <<abstract>>
    status, position
    movement, energy
    sensor_nominal_known
    sensor_true, hidden
    reaction_rules
  }
  class HumanWorker {
    can_pilot_drone
    compliance
  }
  class Drone {
    footprint, line spacing
    batteries, line_of_sight
  }
  class RobotDog {
    max distance to escort
  }
  class RobotProfile {
    platform and sensor values
    e.g. Go2 EDU Plus
  }
  class Organization
  class EquipmentPool

  class Planner {
    plan_day(date)
  }
  class DayPlan {
    date
  }
  class Team
  class SiteTask {
    arrival, time_budget
    sequence, who goes first
  }
  class AgentTask {
    start offset, time budget
    supervisor, pilot or escort
  }
  class SamplingStrategy {
    <<interface>>
    planned_path(site, agent, time, inputs)
  }
  class ParallelLines
  class RandomExploration
  class HotspotDirected
  class Path {
    planned, recorded
    actual, hidden
  }
  class AccessUnit

  FieldAgent <|-- HumanWorker
  FieldAgent <|-- Drone
  FieldAgent <|-- RobotDog
  RobotDog --> RobotProfile
  Organization o-- "4" HumanWorker
  EquipmentPool o-- Drone
  EquipmentPool o-- RobotDog

  Planner --> DayPlan : writes
  DayPlan *-- "1..*" Team
  Team o-- "1..*" FieldAgent : members
  Team *-- "1..*" SiteTask : ordered route
  SiteTask --> "1" AccessUnit : at
  SiteTask *-- "1..*" AgentTask
  AgentTask --> "1" FieldAgent : done by
  AgentTask --> "0..1" HumanWorker : piloted or escorted by
  AgentTask --> "1" SamplingStrategy : preset
  AgentTask --> Path : produces
  SamplingStrategy <|.. ParallelLines
  SamplingStrategy <|.. RandomExploration
  SamplingStrategy <|.. HotspotDirected
```

### 7.3 Who reads and writes what

Arrows show the direction information flows. Nothing goes from the truth to the planner, the estimator or the on-site rules: only through the field engine, as records.

```mermaid
flowchart LR
  subgraph HID["Hidden truth"]
    T["World: patches, true land cover"]
    S["True error rates (d, f) per agent"]
  end
  subgraph FLD["In the field"]
    FE["Field engine"]
    A["On-site reaction rules"]
  end
  PUB["Public data and settings<br/>units, land cover, suitability, roads, calendar"]
  WX["Weather (real past days)"]
  REC["Records (append-only)<br/>Visit, TrackPoint, Report, Flag"]
  EST["Estimator (each night)"]
  BEL["Belief map and observer posteriors"]
  PL["Planner (each morning)"]
  DP["DayPlan"]
  M["Metrics (read only)"]

  T --> FE
  S --> FE
  WX --> FE
  DP --> FE
  PUB --> FE
  FE --> REC
  REC -->|own team, today only| A
  PUB -->|land cover| A
  A -->|reorder own path| FE
  REC --> EST
  PUB --> EST
  EST --> BEL
  BEL --> PL
  PUB --> PL
  REC -->|visits, reports, flags| PL
  WX -->|can the dog work today?| PL
  PL --> DP
  BEL --> M
  T --> M
  S --> M
  REC --> M
```

### 7.4 One day (condition: humans + drone + robot dog)

One example of what the planner can choose: the drone scans first, then the humans check its flags while the dog searches its own part of the site (parallel role). Steps 12 and 13 conflict with the in-view escort rule when Human 2 leaves the dog to check a flag: open question F51.

```mermaid
sequenceDiagram
  autonumber
  participant P as Planner
  participant B as Belief + posteriors
  participant FE as Field engine (sees truth)
  participant D as Drone
  participant H1 as Human 1 (pilot)
  participant H2 as Human 2 (escort)
  participant R as Robot dog
  participant L as Records
  participant E as Estimator

  Note over P,B: Morning
  B->>P: belief, posteriors
  Note over P: also reads budgets, visit history, resume points,<br/>and whether the weather lets the dog work today
  P->>FE: DayPlan (teams, sites, order, presets, time)
  Note over FE,L: Day, in 1-minute steps
  FE->>H1: travel to site 1
  FE->>H2: travel to site 1, with the dog
  Note over D,R: no sensing or action until ON_SITE (R2)
  H1->>D: set up and launch
  Note over H1: can't search while flying
  D->>FE: Grid survey
  H2->>FE: Transects 20 m until the drone lands
  FE->>L: drone visit, footprint, flags, explicit absence
  L-->>H1: today's flags
  L-->>H2: today's flags
  par after the flight
    H1->>FE: Hotspot-directed, then Transects 20 m
  and
    H2->>FE: Hotspot-directed, then Transects 20 m, dog in view
  and
    R->>FE: Dog transects 20 m on its own part
  end
  FE->>L: visits, tracks, reports (some with flag_id), explicit absences
  L-->>H1: the dog's reports also act as flags
  L-->>H2: the dog's reports also act as flags
  FE->>H1: next site ... return to depot
  FE->>H2: next site ... return to depot
  Note over L,E: Night
  L->>E: all records so far
  E->>B: update belief and posteriors
```

The polished HTML version (`diagrams/system.html`) follows once these are reviewed (DESIGN §2.73, §2.141).

---

## 8. Hypotheses and what the simulation can test

### 8.1 Three kinds of claim

A simulation only contains what we put into it. So every hypothesis falls into one of three kinds:

| Kind | Meaning | What a simulation result means |
|---|---|---|
| **Testable** | A claim about our **methods** (estimator, planner) inside a stated model of the world. | A real result: "method X beats method Y when the world behaves like this". |
| **Conditionally testable** | A claim about the **world** (robots, drones, people) whose answer depends on numbers we have to assume. | Not a yes or no, but a **map**: for which assumed values does it hold? Where is the break-even point? |
| **Not testable in simulation** | An empirical claim about real people, robots or plants. | The simulation would only return what we programmed. It needs field data. The simulation can still help **design** the field test (e.g. how many sites are needed to see the effect: a power analysis). |

### 8.2 Hypothesis register

*(decided, §2.112)* **Bold** = main hypotheses; H-SQ1c, H-LA and H-S are supporting. The drone and dog interaction (formerly H-T2) is an extra result of H-T1: the gain of both minus the sum of the separate gains (§2.109). The proposal's claim that human detection varies with density, time and fatigue (formerly H-SQ1b) is not testable in simulation and is left to field data.

| ID | Null H0 / alternative H1 | Kind | How the simulation addresses it | Questions |
|---|---|---|---|---|
| **H-T1** | H0: no difference in map quality between human-only and human-robot teams. H1: human-robot teams do better, **because robots are better at initial scanning** and so direct where humans spend their effort. | **Conditional** | (a) Compare team conditions at **equal cost** across many paired seasons. (b) Sweep the assumed robot and drone numbers (accuracy, speed, flight time, canopy effect) to find the **break-even region**, which is the reported answer *(decided, §2.111)*. (c) **Test the mechanism**, "because of initial scanning": run the same robot as a scout (hotspot-directed humans) and as a parallel searcher. If the gain appears only in scout mode, that supports the stated reason. Three official tests, each against humans only: + drone, + robot dog, + both *(decided, §2.109)*. | none open (F15–F18, F31 decided: §2.104–105, §2.107, §2.109–111) |
| **H-SQ1a** | Per-worker (d, f) can be estimated without ground truth from overlapping surveys. | Testable | The estimator recovery test (PLAN M6); vary overlap, number of observers and robot presence. | |
| H-SQ1c | Robot-dog visits that overlap with humans improve the estimates of human reliability (the proposal's "reference to a ground-based robot"). | Conditional | Supporting. Seasons with vs without the dog's overlap (calibration) visits, at equal cost; compare the error in the estimated human (d, f). Depends on the assumed dog accuracy. | |
| **H-SQ3** (proposal) | A reliability-aware planner builds a more accurate map than a perfect-detection planner or current practice. | Conditional | The gain depends on how different the workers really are. Sweep the spread of worker rates; with identical workers, no gain is expected. | |
| H-LA | Look-ahead beats greedy (DESIGN §2.60). | Testable | Planner comparison within the model. | |
| H-S | Letting the planner choose the strategy beats fixed transects. | Conditional | Depends on the patch model (e.g. edge following only pays if truth is edge-concentrated). Sweep the patch model. | |
| H-SQ2 | Historical data as sensors beats simple aggregation. | Out of v1 scope | Later. | |

### 8.3 Worked example: why H-T1 gives a map, not a yes or no

Made-up numbers, for illustration only. A team has 6 h on a 20 ha woodlot. Walking transects at 20 m spacing and 0.5 m/s covers about 3.6 ha per hour, so a full search takes ~5.6 h.

- **Case A, leaf-off April, open canopy.** A drone flies the site in 30 min and flags 70% of the patches. Humans walk straight to the flags (1.5 h), then search the rest by transects (4 h). They find more patches than transects alone, and they finish with spare time. **H1 holds.**
- **Case B, leaf-on July, closed canopy.** The same drone flags 15% of the patches, plus several false flags. Humans lose 30 min of flight time and 1 h chasing false flags, and search less ground. **H0 or worse.**

The simulation's honest answer to H-T1 is therefore something like "teams with drones beat human-only teams when the drone's detection under the actual canopy is above about X%, and only in these months". It cannot tell us the real X: that needs field trials, which the simulation can help size.

### 8.4 Testing rules to settle before running (pre-registration)

- **Equal cost** *(decided, §2.76)*. "Better" is compared at equal cost; otherwise adding a robot trivially adds effort. *(decided, §2.105)* Cost = all human hours (piloting, escorting, setup and battery swaps included, counted automatically from what each human does) + w_R × dog operating hours + w_D × drone flight hours. The weights stand only for the machines' own cost (purchase, upkeep), in human-hours; they are editable and swept (e.g. w_R ∈ {0, 0.5, 1, 2, 4}, central value 0.5 for the Go2 (§2.123); w_D ∈ {0, 0.1, 0.25}), with w = 0 (only human time counts) as one case. Result: a break-even cost. Money later sets w from prices.
- **Metric** *(decided, §2.104)*. Primary: end-of-season **priority-weighted Brier score** of the belief map against the truth (0 = perfect). Secondary, reported but not used to decide H-T1: AUC, share of high-priority patches found, workdays to reach a target accuracy. Scored on **allowed land** (primary); all land as a secondary metric *(decided, §2.106)*. Cells partly on allowed land count by their share of it; binary with a cutoff is a setting *(decided, §2.131)*.
- **Paired seeds.** Every condition runs on the same true worlds and the same worker draws (common random numbers), so differences come from the condition, not from luck.
- **Effect size, not just p-values.** With enough simulated seasons, any tiny difference becomes "significant". Report the difference with an interval, and decide in advance the **smallest difference that matters**. *(decided, §2.110)* It is the improvement humans only would get from 10% more human hours (one extra set of humans-only seasons). Each of the three official tests uses a 98.3% interval on the per-world improvement, compared with that bar: above it = meaningfully better, within ± the bar = no meaningful difference (H0), below −bar = meaningfully worse, otherwise unclear. Paired t-test p-values are also reported. A trial of ~10 worlds fixes the final number of new worlds.
- **Analysis is separate from the simulation** (§2.110). It reads saved outputs only, so tests and cell-based metrics can change without rerunning. Each run must therefore save at least the final belief and the truth per cell.

---

## 9. Order of work for this approach (no code)

| Step | Output | Ends with (for the user to look at) |
|---|---|---|
| D1 | Agent and object catalog (§2) settled | user confirmed the list (F21–F23, §2.80–82) ✔ |
| D2 | Property and access tables (§3) complete | user reviews the tables; R1–R17 updated ✔ (§2.127–137) |
| D3 | Capabilities, actions and sampling strategies (§4–5) | user picks the v1 strategies and drone model (F1–F14): ✔ (§2.84–103, §2.115–117) |
| D4 | Diagrams: Mermaid finalized, then the polished HTML; a 1–2 page plain-language overview (§2.118) | user reviews the diagram and the overview |
| D5 | Hypotheses and testing rules (§8) | user agrees on H0/H1 wording, metric, equal-cost rule (F15–F20) ✔ (§2.104–113) |
| D6 | Re-derive PLAN.md components and milestones from the spec | user approves the new build order; then the user updates the proposal (§2.113) |
| then | M0 … (PLAN.md §5, revised) | as before: only when the user says to start |
