# System specification: agents, objects and hypotheses (forward approach)

Status: **draft, started 2026-12-17 (session 5); updated 2026-12-30 (session 13).** Decided items are marked *(decided)* and cite `DESIGN.md` §2; the rest is a draft until the user reviews it (step D4, §9). The questions F1–F36 (`DESIGN.md` §6) are all answered; F37–F46, raised during the D2 review, are answered; F49–F57, raised during step D4 and the design feedback of 2026-12-29 (DESIGN §2.150–164), are answered. So are F58–F63 (§2.166–171). F64–F82 are answered (§2.178–196); F83–F90 (fourth review) are open. No code. This file is specification only.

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

The planner first, then the three field agents, which share the abstract class **FieldAgent**. Attributes and methods: Planner §3.11, field agents §3.5–3.6.

| Agent | Role | Decides | Notes |
|---|---|---|---|
| **Planner** | Allocates crews, equipment and strategies to sites, once per day (§2.61). | Who works; teams; which sites, in which order; time per site; strategy per agent per site; which of the run's available equipment to use where *(decided, §2.108)*. | Reads only public layers, the belief, observer posteriors and resources. Greedy + look-ahead (DESIGN §2.60). |
| **HumanWorker** | Main sensor; future actuator (management actions such as spraying or cutting, off in v1, §2.82). | On site only: simple **reaction rules** (§2.72), e.g. visit flagged hotspots first, then resume its strategy. | Hidden true (d, f). Can pilot a drone (F11) and escorts robot dogs (§2.9). |
| **Drone (UAV)** | Aerial pre-scan: flags likely hotspots ahead of humans (§2.69). | Follows its flight plan; no on-site decisions in the draft. | In v1 since §2.69. Detection = base rate × visibility(land cover, date) *(decided, §2.88)*. Needs a pilot within line of sight (F11). |
| **RobotDog (quadruped)** | Ground scan under canopy, in one of three roles per site task: scout, parallel searcher or calibration overlap *(decided, §2.87)*. Scout is off by default, a setting *(decided, §2.179)*. | Simple rules: follow its strategy; flag. | Existing robot parameters (DESIGN §2.29); stays beside its human in v1 *(decided, §2.184)*. |

Not agents *(decided, §2.80)*:
- **Organization** is an object (budget, workers, depot). In v1 it makes no decisions; later it could set availability or jurisdiction.
- The **Estimator** is a component. It turns records into belief and must be usable with real data, so it's kept apart from the planner.

### 2.2 Objects and components

The groups are the same as in §3 and the diagrams (§7). Within a group, the order is **from the whole to its parts**: a class comes before the classes it contains. The last column says where its attributes and methods are listed.

**Places** (public; diagram 7.1)

| Class | What it is | Composed of / linked to | Details |
|---|---|---|---|
| **StudyArea** | The clipped area (Eden Prairie in the pilot, §2.70). | Owns AccessUnits, Cells, Blocks, LandCoverPolygons, the RoadNetwork and Depots. | §3.2 |
| **AccessUnit (site)** | A parcel, merged stacked condo parcels, or a ~4 ha sub-unit of a parcel over 10 ha (§2.97–98). | Lists PIDs; overlaps many Cells (with an area fraction); snaps to one road node. | §3.2 |
| **Block** | 150 m smoothing block (§2.56). | Groups 5 × 5 Cells. | §3.3 |
| **Cell** | 30 m belief cell (§2.18). | Belongs to one Block; overlaps one or more AccessUnits. | §3.3 |
| **LandCoverPolygon** | MLCCS polygon (`C_NUM`), public version. | The truth version (10% reclassified, §2.47) belongs to World. | §3.3 |
| **RoadNetwork** | Drivable roads from OpenStreetMap (§2.33). | Used by TravelModel. | §3.3 |
| **Depot** | Daily start and end point of an organization. | Belongs to an Organization. | §3.3 |

**Truth** (hidden; diagram 7.1)

| Class | What it is | Composed of / linked to | Details |
|---|---|---|---|
| **World** | Hidden ground truth for one run. **All hidden values are here**, and nowhere else (§2.161). | Owns Patches, ObserverTruths, the truth land cover and (optionally) the look-alike layer. | §3.4 |
| **Patch** | One buckthorn patch polygon (§2.39). | Belongs to World; lies in one or more Cells and AccessUnits. | §3.4 |
| **ObserverTruth** | One agent's true error rates and other hidden sensor values. | Belongs to World; one per field agent, linked by `agent_id`. | §3.4 |

**Organizations and equipment** (diagram 7.2)

| Class | What it is | Composed of / linked to | Details |
|---|---|---|---|
| **Organization** | Employer of the workers (§2.37); a separate staff-hours limit is optional (§2.183). One in v1: the city (§2.153). | Has HumanWorkers and a Depot; owns equipment later (§2.40). | §3.7 |
| **EquipmentPool** | Drones and robot dogs available on a day. | Shared pool in v1 (§2.40); per organization later. | §3.7 |
| **RobotProfile** | The values for one robot dog model, e.g. Go2 EDU Plus (§2.120). | Used by RobotDog. | §3.6 |

**Plans** (diagram 7.2)

| Class | What it is | Composed of / linked to | Details |
|---|---|---|---|
| **DayPlan** | The planner's whole output for one day, as one object that contains all the others. | Owns Teams, which own SiteTasks, which own AgentTasks. | §3.8 |
| **Team** | Humans + equipment working together that day. | Members: HumanWorkers, Drones, RobotDogs; owns an ordered list of SiteTasks; checked against team rules (§2.9). | §3.8 |
| **SiteTask** | One team at one site. | Owns AgentTasks (one per member), plus the order between them (e.g. drone first). | §3.8 |
| **AgentTask** | What one agent does at one site. | Points to its agent, its SamplingStrategy and its supervisor. | §3.8 |
| **SamplingStrategy** | Pluggable rule that turns (site, agent, time budget, inputs) into a **planned path** (§4). | Three kinds in v1: ParallelLines, RandomExploration, HotspotDirected. | §3.8 |
| **Path** | The planned route. The route really taken is truth (`World.actual_paths`); the recorded track, with GPS error, is the visit's TrackPoints. | Belongs to one AgentTask. | §3.8 |

**Records and results** (diagram 7.3)

| Class | What it is | Composed of / linked to | Details |
|---|---|---|---|
| **Visit** | One agent's search of one site on one day. Its `absence_declared` field is the explicit absence entry (§2.55). | Has TrackPoints, Reports and Flags. | §3.9 |
| **TrackPoint** | One recorded GPS position. | Belongs to a Visit. | §3.9 |
| **Report** | "Buckthorn here", or the result of checking a flag. | Belongs to a Visit; may point to a Flag. | §3.9 |
| **Flag** | A likely hotspot found by a drone. | Belongs to a Visit. | §3.9 |
| **Belief** | P(buckthorn in cell), habitat weights β, block levels. | Written only by the Estimator. | §3.10 |
| **ObserverPosterior** | Beta posteriors for one observer's (d, f), including drones and robot dogs. | One per observer. | §3.10 |

Records are the real-data interface (PLAN §3.7): written once, never edited (R4).

**Components and shared services** (diagram 7.3)

| Class | What it is | Composed of / linked to | Details |
|---|---|---|---|
| **WorldGenerator** | Creates the World from a seed. | Writes truth. | §3.11 |
| **FieldEngine** | Simulates what physically happens during the day. | Reads World and DayPlan; writes records. | §3.11 |
| **Estimator** | Turns records into the belief and the observer posteriors. | Reads records; writes Belief and ObserverPosterior. | §3.11 |
| **Metrics** | Scores and logs. | Reads everything, changes nothing (R14). | §3.11 |
| **Calendar, Weather, TravelModel, Config, RandomStreams** | Settings and shared services. | Read-only during a run. | §3.11 |

---

## 3. Properties and access (the getter/setter contract)

### 3.1 How to read the tables

Each attribute lists **who may read it** (has a getter) and **who may write it** (has a setter). Roles:

| Code | Role |
|---|---|
| **C** | Configuration and preprocessing: set once before the run starts, then read-only. |
| **W** | World generator (creates the truth). |
| **F** | Field engine: simulates what physically happens (movement, what is in sight, detection draws). The only runtime part that reads truth. |
| **A** | The agent's own on-site reaction rules. They see only what the agent and its team have sensed today, plus the site's unchecked robot finds from earlier days *(decided, §2.176)*; never truth or the belief. |
| **P** | Planner. |
| **E** | Estimator. |
| **M** | Metrics and logging (reads everything, writes nothing back into the simulation). |
| **all** | Everyone. |

"Hidden" means truth: readable only by **F** and **M**. The code checks this rule with an automated test (R1); the other read and write rules are documentation that the code follows *(decided, §2.182)*. Types and units are placeholders.

**Format rules** *(2026-12-29, §2.145)*
- Every class has its own heading, a one-line description, one attribute table and its methods. "Methods: none" means the class only holds data.
- **Class names** are written `LikeThis`; **attribute and method names** `like_this`, one per row. Units and default values go in the other columns, not in the name.
- **All hidden truth is in `World`, `Patch` and `ObserverTruth`** (§3.4), looked up by ID. No other class holds or links to it, so the planner and estimator can't reach it through an object they are allowed to read *(decided, §2.161)*.
- An agent's method is a request: the field engine checks the preconditions (§5.2) and writes the effects (R3).

### 3.2 Places: StudyArea and AccessUnit

#### StudyArea
The area one run covers. Owns all the map layers.

| Attribute | Type / units | Read | Write | Notes |
|---|---|---|---|---|
| name | str | all | C | "Eden Prairie" in the pilot (§2.70). |
| clip_area | polygon | all | C | A setting. |
| access_units | list[AccessUnit] | all | C | |
| cells | list[Cell] | all | C | |
| blocks | list[Block] | all | C | |
| land_cover | list[LandCoverPolygon] | all | C | Public version. |
| road_network | RoadNetwork | P, F | C | |
| depots | list[Depot] | P, F, M | C | |

Methods: none.

#### AccessUnit (site)
The place a team is sent to: a parcel, merged condo parcels, or a sub-unit of a large parcel.

| Attribute | Type / units | Read | Write | Notes |
|---|---|---|---|---|
| unit_id | str | all | C | |
| pids | list[str] | all | C | Stacked condos merged (§2.48). |
| parent_parcel | str or none | all | C | Parcels over 10 ha are split into ~4 ha sub-units that keep the parent's access permission (§2.97), by a pluggable rule list: major roads and water first, land-cover edges second, then a 210 m grid, then sliver merging (§2.98). |
| geometry | polygon | all | C | |
| area | m² | all | C | |
| habitable_area | m² | all | C | Habitable = 1 − impervious share (L1). |
| owner_category | enum | all | C | Derived; no names (privacy rule). Matched by exact owner patterns, not single words: "Hennepin" and "school" also match private owners. The airport's owner is its own category and is not allowed land (§2.163). |
| suitability | float | all | C | Priority only (§2.13). |
| has_score | bool | all | C | Whether the county file has a suitability score for it. |
| landcover_fractions | dict[C_NUM → share] | P, E, A, F, M | C | Public MLCCS version. |
| cell_overlaps | list[(Cell, fraction)] | all | C | The same table as `Cell.unit_overlaps`, seen from the unit. |
| access_node | road-node id | P, F | C | §2.33. |
| access_permission | enum: allowed / not allowed; later: with permission | P, F, M | C | *(decided, §2.77)* no private residential land in v1; it's a candidate filter (setting). *(decided, §2.106)* Default: **public owners only** (city, county, park district, state, federal, Metropolitan Council, school district, watershed district); the allowed owner categories and tax classes are an editable list in config. Drones don't fly over land that isn't allowed (setting). |
| airspace | enum: free / authorization needed / no-fly | P, F | C | *(decided, §2.78)* needed because Flying Cloud Airport is in Eden Prairie. *(decided, §2.103)* From the FAA UAS Facility Map ceiling in the unit: no restriction = free; ceiling ≥ 100 ft = allowed after a fixed authorization delay (setting, 0 days in v1); 0 ft = no-fly in v1 (later: allowed after a long delay). |
| drone_permission | bool | P, F, M | C | Whether the owner allows drone flights; false for the owner categories in `Config.no_drone_owners`. Separate from `airspace` *(decided, §2.191)*. |
| visit_history | list[visit_id] | P, E, M | F (append) | Public record of who searched when. |
| finished_lines | dict[preset → set of line numbers] | P, F | F | Each parallel-lines preset has fixed, numbered lines for the whole unit. The next visit starts at the first unfinished line (§2.97, a setting), also when several people share the unit. Once all lines are finished, the next pass is shifted by half the line spacing, except for calibration visits, which repeat the same lines *(decided, §2.128, §2.161)*. |

Methods: none.

### 3.3 Places: Block, Cell and the other map layers

#### Block
A 150 m square of 5 × 5 cells, used for spatial smoothing (§2.56). Its infestation level is in `Belief.block_levels`.

| Attribute | Type / units | Read | Write | Notes |
|---|---|---|---|---|
| block_id | str | all | C | |
| geometry | polygon | all | C | |
| neighbors | list[Block] | E | C | Neighbouring blocks have correlated levels (§2.56). |

Methods: none.

#### Cell
A 30 m square of the belief map. *(decided, §2.81)* Cells stay whole squares and are not clipped at parcel boundaries. Its estimated probability is in `Belief.cell_probability`.

| Attribute | Type / units | Read | Write | Notes |
|---|---|---|---|---|
| cell_id | str | all | C | |
| geometry | polygon | all | C | |
| block | Block | all | C | |
| landcover_fractions | dict[C_NUM → share] | P, E, F, M | C | Public version. |
| unit_overlaps | list[(AccessUnit, fraction)] | all | C | The only link between the two spatial layers (§2.3). |

Methods: none.

#### LandCoverPolygon
One MLCCS polygon, as mapped by the county.

| Attribute | Type / units | Read | Write | Notes |
|---|---|---|---|---|
| polygon_id | str | all | C | |
| geometry | polygon | all | C | |
| class_code | int (`C_NUM`) | all | C | Key for the habitat (§2.17) and visibility (§2.88) tables. |
| class_name | str (`C_TEXT`) | all | C | |

Methods: none.

#### RoadNetwork
The drivable roads, from OpenStreetMap (§2.33). Other classes use it through `TravelModel`.

| Attribute | Type / units | Read | Write | Notes |
|---|---|---|---|---|
| nodes | list[(node id, point)] | P, F | C | Junctions and road ends; units and depots snap to the nearest one. |
| edges | list[(node, node, length m, road class)] | P, F | C | Road segments between nodes. |
| edge_travel_times | min per edge | P, F | C | From length and speed, before the traffic factor. |

Methods: none.

#### Depot
Where an organization's workers start and end the day (§2.40).

| Attribute | Type / units | Read | Write | Notes |
|---|---|---|---|---|
| depot_id | str | all | C | |
| location | point | P, F, M | C | Placeholder points in v1, replaceable by a list (§2.40). |
| road_node | road-node id | P, F | C | |

Methods: none.

### 3.4 Truth: World and Patch

Everything in this section is hidden.

#### World
The ground truth for one run. The generator creates it; the field engine adds what really happens during the season.

| Attribute | Type / units | Read | Write | Notes |
|---|---|---|---|---|
| patches | list[Patch] | F, M | W | The master truth (§2.39). |
| observer_truths | dict[agent_id → ObserverTruth] | F, M | W | §2.161. |
| land_cover | list[polygon with class] | F, M | W | MLCCS with 10% of polygons reclassified (§2.47). |
| look_alikes | list[Patch] or none | F, M | W | Off by default (§2.34). |
| occupied_cells | set[cell_id] | F, M | W | Derived. A cell is in it if it holds the largest part of a patch, or at least 25 m² of it (a setting) *(decided, §2.130)*. |
| actual_positions | dict[agent_id → point] | F, M | F | Where each agent really is now. |
| actual_paths | dict[task_id → list[(time, point)]] | F, M | F | What was really walked or flown, with deviations. |

| Method | Called by | What it does |
|---|---|---|
| patches_in_sight(path, radius) | F | Returns the patches within sight of a stretch of actual path. |
| patches_in_unit(unit_id) | F, M | Returns the patches in one access unit. |

#### Patch
One buckthorn patch.

| Attribute | Type / units | Read | Write | Notes |
|---|---|---|---|---|
| patch_id | str | F, M | W | |
| geometry | polygon | F, M | W | |
| diameter | m | F, M | W | |
| species | str | F, M | W | |
| difficulty | shift in log-odds of being found | F, M | W | How much harder (or easier) this patch is to find **for every observer**, e.g. hidden by undergrowth *(decided, §2.151)*. 0 for all patches when the switch is off. The estimator doesn't know about it. |
| density | stems/m² | F, M | W | Later. |

| Method | Called by | What it does |
|---|---|---|
| visible_from_above(date) | F, M | Probability from the visibility table for the patch's land-cover class and the date *(decided, §2.88)*; patch size also matters only if `FieldEngine.size_effect` is on (off by default) *(decided, §2.89, §2.175)*. |

#### ObserverTruth
One field agent's hidden sensor values, drawn once per run (§2.10, §2.44).

| Attribute | Type / units | Read | Write | Notes |
|---|---|---|---|---|
| agent_id | str | F, M | W | Links it to the FieldAgent. |
| d | probability | F, M | W | Detection rate for a patch of normal difficulty, outside the good-visibility windows. Average human and dog 0.75 *(decided, §2.187)*. Drone: the base rate, multiplied by visibility(`C_NUM`, date) *(decided, §2.88)*. |
| f | probability | F, M | W | Chance of a false report in an empty 30 m cell when all of its ground is looked at; smaller in proportion when only part is looked at *(decided, §2.186)*. Average human, dog and drone 0.03 *(decided, §2.187, §2.195)*; for a drone, the share is what its footprint covered. |
| sight_radius | m | F, M | W | Equals the nominal one in v1; a setting lets it differ *(decided, §2.132)*. |
| size_class_noise | probability table | F, M | W | How often the size class is misjudged (§2.59). |

Methods: none.

### 3.5 Field agents: FieldAgent (shared by humans, drones and dogs)

#### FieldAgent
What every field agent has. HumanWorker, Drone and RobotDog add their own attributes in §3.6. Its true error rates and true position are not here but in `World` (§3.4).

| Attribute | Type / units | Read | Write | Notes |
|---|---|---|---|---|
| agent_id | str | all | C | The `observer_id` in records. |
| agent_type | str | all | C | Declared in config, not hard-coded (R9). |
| organization | Organization or none | all | C | None for equipment in the shared pool (§2.40). |
| home_depot | Depot | P, F | C | Robots and drones: pool at any depot (§2.40). |
| status | enum: AT_DEPOT, TRAVELING, ON_SITE, IDLE, CHARGING, DONE | P (morning snapshot), F, A, M | F | Gate for every on-site action (R2). |
| recorded_position | point | E, M, A | F | True position + GPS error. |
| current_site | AccessUnit or none | F, A, M | F | Set on arrival, cleared on exit. |
| speed | m/s | P, F | C | Known to the planner (§2.29). Human 0.5, dog 0.5 (swept, §3.6), drone 5. |
| speed_factors | dict[C_NUM → factor] | P, F | C | Slower in dense cover. |
| terrain_access | set of land-cover classes | P, F | C | E.g. no open water. |
| wander_sd | m | F | C | Human ~3, dog ~1 (PLAN §3.4). |
| gps_sd | m | F, E (as accuracy field), M | C | Human 8, dog 8 (3 is a tested value) *(decided, §2.139)*, drone 3 (flag position, §2.94). The estimator uses it (§2.129). |
| nominal_sight_radius | m | P, E, F | C | What the system is allowed to know: human 5, dog 3 *(decided, §2.132, §2.134)*. Drones use `footprint_width`. |
| energy_left | min | P (plan), F, A, M | F | Battery left (dog, drone) or workday left (human). |
| weather_limits | allowed range of daily high °C, precipitation mm, wind m/s | P, F | C | No work on days outside them. **Every agent type has limits** *(decided, §2.159)*; the temperature is the daily high. Humans: −5 to 35 °C, under 10 mm. Drones: 0 to 40 °C, under 1 mm, wind below 10 m/s (also run without the wind rule) *(decided, §2.170)*. Dogs: from their profile. All placeholders. A switch turns them off. |
| reaction_rules | pluggable on-site policy | F | C | §2.72. Inputs: what the team sensed today, the site's unchecked robot finds from earlier days *(decided, §2.176)* and public land cover; never the belief (§2.91). Which presets react to flags: a setting with three levels, preset only (default) / nearby flags / all flags *(decided, §2.93)*. |
| hours_used_today | h | P, M | F | Counts against the season cost limit. |

| Method | Called by | What it does |
|---|---|---|
| travel_to(site) | F | Drives or walks to the site; on arrival `status` becomes ON_SITE. |
| execute(agent_task) | F | Follows the task's path and senses along it. |
| report_absence() | F | Writes the explicit "searched, nothing else found" entry at the end of a visit (§2.55, §2.92, §2.95). |
| return_to_depot() | F | Ends the day. |

### 3.6 Field agents: HumanWorker, Drone, RobotDog and RobotProfile

#### HumanWorker
A person who searches, pilots or escorts.

| Attribute | Type / units | Read | Write | Notes |
|---|---|---|---|---|
| straying_chance | probability | F | C | Behavior component. |
| compliance | share | F, M | C | Share of visits on which the worker follows the assigned strategy; otherwise Random exploration. Default 100%, a setting *(decided, §2.115)*. |
| can_pilot_drone | bool | P, F | C | Part 107 certificate; default 2 certified pilots among the 8 workers, a setting *(decided, §2.103, §2.164)*. Pilot hours count against the season cost limit. |
| survey_days_per_week_max | days | P, F | C | 2, a setting *(decided, §2.154)*: city staff have other work too. |
| can_manage | set of management action types | P, F | C | Later. Which management actions this worker may do (e.g. herbicide needs a license); empty in v1 (§2.82). |

| Method | Called by | What it does |
|---|---|---|
| react(flags) | F | Reorders the worker's own path toward flags, if the reaction rules allow it (§2.91, §2.93). |
| manage(patch, action_type) | F | Later; off in v1 (§2.82). |

#### Drone
Scans from above. All numbers are editable placeholders (§2.102).

| Attribute | Type / units | Read | Write | Notes |
|---|---|---|---|---|
| altitude | m | P, F | C | 30. Does not affect detection in v1 (§2.88). |
| footprint_width | m | P, E, F | C | ~50. Read by E because the footprint is the drone's coverage (§2.95). |
| line_spacing | m | P, F | C | ~16 (70% side overlap). |
| battery_minutes | min | P, F | C | 25 usable per battery *(decided, §2.102, also the rows below)*. |
| batteries_per_day | count | P, F | C | 6. |
| swap_time | min | P, F | C | 5. |
| setup_time | min | P, F | C | 10. |
| teardown_time | min | P, F | C | 5. |
| line_of_sight_range | m | P, F | C | 500 from the pilot (R7). |
| flag_delay | enum: next_workday / same_day | P, F | C | When its flags reach crews and planner. Default: next workday; same day (on landing) is tested *(decided, §2.187)*. |
| pilot_required | bool | P, F | C | R7. The pilot is named per site task in `AgentTask.supervisor` (§2.143). |
| visibility_table | dict[(C_NUM, leaf-on / leaf-off) → factor] | P, E, F, M | C | *(decided, §2.88)* Editable. Which value applies follows `Calendar.good_visibility_windows` (§2.159): leaf-off at strength 1, leaf-on at 0, in between for the rest. The estimator knows the table's **shape** and learns the base rate and f (switch: ignore the shape). Possible source for real values: a canopy study in Hawaii (§2.165). |
| output_form | enum: hotspot points / cell yes-no | all | C | Flags are evidence for the estimator by default *(decided, §2.83)*. |

| Method | Called by | What it does |
|---|---|---|
| setup(), teardown() | F | Time cost at each site. |
| swap_battery() | F | Time cost; needs a battery left. |
| flag(point, confidence) | F | Writes a Flag. |

#### RobotDog
Scans on the ground. Everything that depends on the model comes from its profile.

| Attribute | Type / units | Read | Write | Notes |
|---|---|---|---|---|
| profile | RobotProfile | all | C | Which dog model the run uses. v1 example: **Unitree Go2 EDU Plus**; another model is another profile, no code changes *(decided, §2.120)*. |

| Method | Called by | What it does |
|---|---|---|
| setup(), teardown() | F | Time cost at each site. |
| swap_battery() | F | Time cost; needs a battery left. |
| react(flags) | F | On Dog hotspot-directed only (§2.87). |

Its presence reports also act as flags for its teammates *(decided, §2.92)*, so it needs no separate `flag` method.

#### RobotProfile
The values for one dog model, in separate platform and sensor parts (§2.121). It also fills in the dog's `speed`, `terrain_access`, `gps_sd`, `nominal_sight_radius` and `weather_limits` (§3.5), and the generator's values for its true d and f (§3.4).

| Attribute | Type / units | Read | Write | Notes |
|---|---|---|---|---|
| model_name | str | all | C | |
| speed | m/s | P, F | C | 0.5. Equals the human default, so it is **swept** in H-T1 (e.g. 0.5 / 1.0 / 1.5) *(decided, §2.87)*. |
| battery_minutes | min | P, F | C | 120 usable per battery *(decided, §2.121)*. |
| batteries_per_day | count | P, F | C | 2 *(decided, §2.121)*. |
| swap_time | min | P, F | C | 10. |
| setup_time | min | P, F | C | 15, setup and teardown together (§2.29). |
| weather_limits | °C range, mm | P, F | C | *(decided, §2.126)* Go2: daily high 5–35 °C, precipitation < 1 mm; no work outside them; a switch turns this off. |
| time_loss_share | share 0–1 | P, F | C | Average share of on-site time that the dog and its escort lose to getting stuck and similar delays *(decided, §2.184)*. Default 0.4; 0, 0.2 and 0.6 are tested *(decided, §2.187)*. |
| stuck_rate | events per km, per land-cover class | P, F | C | Later: the detailed version of `time_loss_share` (§2.122, §2.124). |
| stuck_time_cost | min per event | P, F | C | Later (§2.124). |
| max_escort_distance | m, per land-cover class | P, F | C | Later (§2.125). In v1 the dog stays beside its escort, who is named in `AgentTask.supervisor` *(decided, §2.143, §2.184)*. |

Methods: none.

### 3.7 Organizations and equipment: Organization and EquipmentPool

#### Organization
An employer. An object, not an agent (§2.80).

| Attribute | Type / units | Read | Write | Notes |
|---|---|---|---|---|
| organization_id | str | all | C | |
| workers | list[HumanWorker] | all | C | v1: one organization, the city, with 8 workers *(decided, §2.150, §2.153)*. Several organizations are a setting. |
| depot | Depot | all | C | |
| staff_hours_limit | h or none | P, M | C | Optional separate cap on human hours. Default none: human hours are whatever `Config.season_cost_limit` leaves after machine costs. When set, both limits apply *(decided, §2.183)*. |
| crew_per_day_max | workers | P, F | C | 4 *(decided, §2.153)*. |
| weekly_hours_max | h | P, F | C | 80 for the whole crew *(decided, §2.154)*; 128 is tested. |
| weekly_hours_plan | dict[week → h] | P, M | C | How the season's hours are spread, from `Config.hours_schedule` (§2.154). Without it, a planner that looks 5 days ahead would spend everything by June. |
| hours_used | h | P, M | F | §2.37, R8. |
| equipment | list[Drone or RobotDog] | P, F | C | Later: organization-owned robots or drones. |

Methods: none.

#### EquipmentPool
The drones and dogs shared by all organizations (§2.40).

| Attribute | Type / units | Read | Write | Notes |
|---|---|---|---|---|
| drones | list[Drone] | P, F | C | Which ones exist depends on the run's team condition (§2.108). How many: `Config.drone_count`. |
| robot_dogs | list[RobotDog] | P, F | C | As above; how many: `Config.robot_dog_count`. |
| available_today | list[Drone or RobotDog] | P, F | C / F | Leaves out those in use or charging. |

Methods: none.

### 3.8 Plans: DayPlan, Team, SiteTask, AgentTask, SamplingStrategy and Path

#### DayPlan
The planner's whole output for one day. `plan_day()` returns this one object, and everything else the planner decides is inside it: DayPlan → Teams → SiteTasks → AgentTasks. Fixed once issued; no re-planning within the day (§2.61, R5).

| Attribute | Type / units | Read | Write | Notes |
|---|---|---|---|---|
| date | date | F, M | P | |
| teams | list[Team] | F, M | P | |

| Method | Called by | What it does |
|---|---|---|
| validate() | P, F | The check in R6: team rules, budgets, weekly limits, cost limit, battery, line of sight, no-fly zones. |

#### Team
The people and equipment that work together that day.

| Attribute | Type / units | Read | Write | Notes |
|---|---|---|---|---|
| members | list[FieldAgent] | F, M | P | Must pass the team rules (R6). Drone rules *(decided, §2.101)*: at most 1 drone per team in v1 (setting); with more drones later, at least as many humans as drones; the pilot doesn't search while flying; a pilot may escort a dog at the same time; drones don't count toward the ground-robot limits. |
| site_tasks | list[SiteTask], in route order | F, M | P | |

Methods: none. The team condition is a setting of the whole run (§2.108), so it is in `Config`.

#### SiteTask
One team's work at one site.

| Attribute | Type / units | Read | Write | Notes |
|---|---|---|---|---|
| site | AccessUnit | F, M | P | |
| arrival | time | F, M | P | |
| time_budget | min | F, M | P | |
| agent_tasks | list[AgentTask] | F, M | P | One per member. |
| sequence | order between agent tasks | F, A | P | E.g. "drone flies first, then humans check its flags". *(decided, §2.142)* While the drone flies, the other humans start on Transects 20 m and switch to the flags when they arrive (setting: wait instead). By default flags arrive the next workday, so this order only matters with `flag_delay` = same_day *(decided, §2.187)*. A site task may also be **drone-only** (pilot + drone, Grid survey, no ground search) on any day; the `drone_use` setting can restrict the planner to one kind *(decided, §2.100)*. |
| dog_role | enum: none / scout / parallel / calibration | F, A, M | P | Dog first (scout), same time on a separate part (parallel), or on ground a human covered (calibration) *(decided, §2.87, §2.161)*. Only roles in `Config.dog_roles_allowed`. |

Methods: none.

#### AgentTask
What one agent does at that site.

| Attribute | Type / units | Read | Write | Notes |
|---|---|---|---|---|
| task_id | str | F, M | P | |
| agent | FieldAgent | F, A, M | P | |
| area | polygon | F, A | P | The part of the site this agent covers *(decided, §2.161)*. Agents searching at the same time get separate parts; a calibration visit gets a part someone else covered. |
| strategy | SamplingStrategy | F, A | P | A preset from the configured menu (R12). All humans on a team share one preset at a site (§2.86), except a dog's escort: see `supervisor`. |
| start_offset | min after arrival | F, A | P | |
| time_budget | min | F, A | P | |
| supervisor | HumanWorker or none | F, A | P | Drone and dog tasks only: the human who pilots or escorts it at this site; can change between sites *(decided, §2.143)*. A pilot must have `can_pilot_drone`; the pilot's own search task starts after landing. A pilot can't escort a dog while flying *(decided, §2.184)*. |

Methods: none.

#### SamplingStrategy
The rule for how an agent searches a site (§4). An interface: the three kinds below fill it in.

| Attribute | Type / units | Read | Write | Notes |
|---|---|---|---|---|
| preset_name | str | all | C | E.g. "Transects 20 m". Used in the menu and in outputs (§2.86). |

| Method | Called by | What it does |
|---|---|---|
| planned_path(site, agent, time, inputs) | F, P (fast model) | Returns the planned path. Pure function: changes nothing (R12). |

| Kind | Own attributes (all Read: P, F; Write: C) | Presets in v1 |
|---|---|---|
| **ParallelLines** | `line_spacing` (m), `orientation` (degrees; default the long axis), `start_corner` | Transects 20 m, Transects 10 m, Grid survey, Dog transects 20 m, Dog transects 10 m |
| **RandomExploration** | `step_length` (m), `turning_spread` (degrees) | Random exploration (human, dog) |
| **HotspotDirected** | `search_radius` (m; 15), `visit_order` (nearest first by default / highest confidence first; §2.146), `fallback` (preset) | Hotspot-directed, Dog hotspot-directed |

#### Path
The planned route of one agent task.

| Attribute | Type / units | Read | Write | Notes |
|---|---|---|---|---|
| agent_task | AgentTask | F, M | F | |
| planned_points | list[point] | F, M | F | From `planned_path`; the planner computes its own copy in its fast model. |

Methods: none. The route really taken is hidden (`World.actual_paths`); the recorded one, with GPS error, is the visit's TrackPoints (§3.9).

### 3.9 Records: Visit, TrackPoint, Report and Flag

Append-only (R4). Written only by the field engine, or by the real-data adapter in its place (R3, R10).

#### Visit
One agent's search of one site on one day.

| Attribute | Type / units | Read | Write | Notes |
|---|---|---|---|---|
| visit_id | str | E, P, A (own team, today), M | F | |
| observer_id | agent_id | E, P, A (own team, today), M | F | |
| date | date | E, P, A (own team, today), M | F | |
| start_time | time | E, P, A (own team, today), M | F | |
| end_time | time | E, P, A (own team, today), M | F | |
| site | AccessUnit | E, P, A (own team, today), M | F | |
| species_searched | list[str] | E, P, A (own team, today), M | F | |
| absence_declared | bool | E, P, A (own team, today), M | F | The explicit absence entry: "where I searched, I found nothing apart from my reports" (§2.55). It says nothing about how much of the site was searched: the track shows that. |
| strategy | preset name | E, P, A (own team, today), M | F | §2.68. |
| footprint | polygon or none | E, P, A (own team, today), M | F | Drone flights only: the ground its camera covered. Recorded even if there are no flags, because that is evidence of absence (§2.95, §2.161). |

Methods: none.

#### TrackPoint
One recorded GPS position, with error.

| Attribute | Type / units | Read | Write | Notes |
|---|---|---|---|---|
| visit_id | str | E, M | F | |
| time | time | E, M | F | |
| x, y | m | E, M | F | |
| gps_accuracy | m | E, M | F | A fixed value per observer type in v1 (§2.138). |

Methods: none.

#### Report
"Buckthorn here", or the result of checking a flag.

| Attribute | Type / units | Read | Write | Notes |
|---|---|---|---|---|
| report_id | str | E, P, A (own team), M | F | Needed because a dog's report can act as a flag (§2.92). |
| visit_id | str | E, P, A (own team), M | F | |
| time | time | E, P, A (own team), M | F | |
| x, y | m | E, P, A (own team), M | F | |
| gps_accuracy | m | E, P, A (own team), M | F | A fixed value per observer type in v1 (§2.138). |
| species | str | E, P, A (own team), M | F | |
| present | bool | E, P, A (own team), M | F | |
| size_class | enum or none | E, P, A (own team), M | F | Optional (§2.59). |
| confidence | 0–1 or none | E, P, A (own team), M | F | Optional. |
| flag_id | str or none | E, P, A (own team), M | F | A link, set only when the report is a check of a flag, present yes or no (§2.91): the `flag_id` of the Flag that was checked, or the `report_id` of a dog's report acting as a flag. Empty for ordinary reports. |

Methods: none.

#### Flag
A likely hotspot found by a drone. *(decided, §2.83)* An observation for the estimator by default, with the flagging observer's reliability learned like a human's; a switch makes flags guidance only. A drone flight also writes a Visit, its footprint as coverage and an explicit absence entry, so no flag = evidence of absence (switch, §2.95).

A flag is **open** until a Report points to it (`Report.flag_id`), whether the check says yes or no. Crews see a site's open flags from any earlier day; the same goes for a dog's presence reports *(decided, §2.176)*. Below, "own team" therefore includes later teams at that site while the flag is open.

| Attribute | Type / units | Read | Write | Notes |
|---|---|---|---|---|
| flag_id | str (unique) | E (unless guidance-only), P, A (own team), M | F | Needed because `Report.flag_id` points to it. |
| visit_id | str | E (unless guidance-only), P, A (own team), M | F | The flight it came from. |
| observer_id | agent_id | E (unless guidance-only), P, A (own team), M | F | |
| time | time | E (unless guidance-only), P, A (own team), M | F | |
| x, y | m | E (unless guidance-only), P, A (own team), M | F | Position error sd 3 m; evidence of at least one patch in the cell containing the point (§2.94). |
| confidence | 0–1 | E (unless guidance-only), P, A (own team), M | F | Recorded; v1 uses it only if flags are ordered by confidence (§2.96, §2.146). |

Methods: none.

### 3.10 Results: Belief and ObserverPosterior

#### Belief
The current estimate of where buckthorn is.

| Attribute | Type / units | Read | Write | Notes |
|---|---|---|---|---|
| cell_probability | dict[Cell → probability] | P, M | E | On-site rules may **not** read it *(decided, §2.91)*. |
| habitat_weights | dict[C_NUM → β] | P, M | E | Learned (§2.16). |
| block_levels | dict[Block → level] | P, M | E | §2.56. |

Methods: none. The planner makes its own local copies for look-ahead (§2.60).

#### ObserverPosterior
What is currently known about one observer's reliability.

| Attribute | Type / units | Read | Write | Notes |
|---|---|---|---|---|
| observer_id | agent_id | P, M | E | |
| d_posterior | Beta distribution | P, M | E | Detection rate. |
| f_posterior | Beta distribution | P, M | E | False-positive rate, same definition as the true f *(decided, §2.186)*. |

Methods: none.

### 3.11 Planner, components and shared services

These classes mostly **do** things, so they have few attributes: mainly settings.

#### Planner
Decides once per day who goes where and how (§2.60–61). An agent.

| Attribute | Type / units | Read | Write | Notes |
|---|---|---|---|---|
| lookahead | bool | P, M | C | Off = the greedy planner (§2.60), which all H-T1 runs use *(decided, §2.160)*. |
| horizon_days | workdays | P, M | C | 5 (§2.62). |
| candidate_plan_count | count | P, M | C | 20 (§2.62). |
| reliability_weight | number (λ) | P, M | C | How much learning about the observers' reliability counts, compared with learning about the map (§2.57, §2.64). Tested at 0, 1, 10 and 100 *(decided, §2.188)*; the team comparisons use 1 *(decided, §2.196)*. |
| calibration_share | share or none | P, M | C | Share of the dog's visits that must be calibration visits. Default none: the planner chooses. 0, 0.25 and 0.5 for H-SQ1c *(decided, §2.188)*. |
| coverage_curves | dict[(AccessUnit, preset) → curve] | P, M | C | Computed once before the season, from public data only (§2.99). |

| Method | Called by | What it does |
|---|---|---|
| plan_day(date) | main loop | Returns a DayPlan. |

#### WorldGenerator

| Attribute | Type / units | Read | Write | Notes |
|---|---|---|---|---|
| prevalence_target | share of habitable cells | W, M | C | 20% (§2.31); 5, 10 and 40% are tested *(decided, §2.190)*. |
| clump_spread | m | W, M | C | How far patches lie from their cluster's centre. Default ~50; 25 (tighter) and 100 (looser) are tested, placeholders *(decided, §2.190)*. |
| patch_size_distribution | distribution, m | W, M | C | Lognormal, median 8, 90th percentile 35 (§2.39). |
| reclassified_share | share | W, M | C | 10% (§2.47). |
| difficulty_spread | standard deviation, log-odds | W, M | C | How much patches differ in `Patch.difficulty` *(decided, §2.151)*. 0 = switch off; on: 1.0, and 1.5 as an extra test *(decided, §2.169)*. |

| Method | Called by | What it does |
|---|---|---|
| generate(study_area) | main loop | Returns a World. |

#### FieldEngine

| Attribute | Type / units | Read | Write | Notes |
|---|---|---|---|---|
| time_step | min | F, M | C | 1 (§2.119, R15). |
| size_effect | log-odds per ln(size) | F, M | C | How much easier large patches are to find for humans and dogs: a shift of `size_effect` × ln(diameter ÷ 8 m) *(decided, §2.175)*. 0 = switch off (default); on: 0.85. When on, drones use their factors per size class instead (§2.89). The estimator doesn't know about it. |

| Method | Called by | What it does |
|---|---|---|
| execute(day_plan) | main loop | Runs one day and writes the records. |

#### Estimator

| Attribute | Type / units | Read | Write | Notes |
|---|---|---|---|---|
| min_coverage | share | E, M | C | 10% (§2.52). |
| patch_size_assumption | distribution, m | E, M | C | The patch sizes assumed when computing coverage: the chance that a patch came within sight, averaged over this distribution *(decided, §2.157; replaces the single 8 m of §2.136)*. Default: the same shape as `patch_size_distribution`; wrong shapes are tested too. |
| smoothing | enum: blocks / independent cells | E, M | C | §2.51, §2.56. |
| rate_model | enum: per observer / shared / perfect | E, M | C | Whose error rates are learned: each observer's own (default); one d and f for all human workers (baseline); or none, everyone assumed near-perfect (baseline; d = 0.99, f = 0.01) *(decided, §2.158, §2.168)*. |
| starting_chance | dict[C_NUM → chance] | E, M | C | Chance of buckthorn assumed for a land-cover class before any search. Default: 1% for open lawn; all other classes are learned from the records *(decided, §2.192)*. |
| use_flags | bool | E, M | C | Off = flags are guidance only (§2.83). |
| robot_dog_prior | enum: unknown / known / wrong | E, M | C | What the estimator believes about the dog's d and f before the season: nothing (default), a narrow guess around the true values, or a narrow guess that is off *(decided, §2.174)*. |
| use_gps_error | bool | E, M | C | Off = the whole report counts for the cell of its point (§2.129). |

| Method | Called by | What it does |
|---|---|---|
| update(records) | main loop (each night) | Writes Belief and ObserverPosterior. |
| sample_belief() | P | Draws a possible world from the belief (§2.60). |
| what_if(belief_copy, observations) | P | Fast update of a local copy (§2.60). |

#### Metrics

Attributes: none.

| Method | Called by | What it does |
|---|---|---|
| score(belief, world) | main loop | Brier score and the other metrics (§8.4). |
| log_day(date) | main loop | Saves the day's outputs (R16). |
| overlap_counts(records) | main loop | Counts the cells searched by two, and by three or more, different observers over the season, also per pair of observers *(decided, §2.174)*. |

#### Calendar

| Attribute | Type / units | Read | Write | Notes |
|---|---|---|---|---|
| season_start, season_end | date | all | C | Apr 1 – Nov 30 (§2.28). |
| holidays | list[date] | all | C | |
| hours_per_day | h | all | C | 8, including travel. |
| good_visibility_windows | list[(start, end, strength 0–1)] | all | C | When buckthorn is green and its surroundings are bare: Oct 15 – Nov 30 (1.0, rising from 0 over Oct 1–15 as in §2.66) *(decided, §2.154, §2.159)*. A spring window, Apr 20 – May 15 at strength 0.5 (half the fall benefit), is off by default and an extra test, because the evidence for it is weak *(decided, §2.171)*. |
| missed_share_removed | share 0–1, per agent type | all | C | In a window of strength s, humans and dogs miss fewer patches: detection that day = 1 − (1 − d) × (1 − this share × s). Default 0.5; 0.25 and 0.75 are tested *(decided, §2.167)*. Example at full strength: 75% → 88%. The estimator knows the windows and this share (§2.65). Drones use their `visibility_table` instead, so nobody gets the benefit twice. |

| Method | Called by | What it does |
|---|---|---|
| is_workday(date) | all | Weekday and not a holiday. |

#### Weather
Real past days, one past year per simulated season (§2.126).

| Attribute | Type / units | Read | Write | Notes |
|---|---|---|---|---|
| limits_on | bool | P, F, M | C | Off = every workday is usable. Off until the first SQ1 result (M6), on after that *(decided, §2.180)*. |
| source_year | year | M | C | The same for all team conditions. |
| daily_high | °C per date | F, M | C | Not read by the planner *(decided, §2.133)*. |
| precipitation | mm per date | F, M | C | As above. |
| wind | m/s per date | F, M | C | The day's fastest 2-minute wind *(decided, §2.170)*. Not read by the planner. |
| usable_day_share | share per month and agent type | P, F, M | C | What the planner uses for later days *(decided, §2.133)*. |

| Method | Called by | What it does |
|---|---|---|
| can_work(date, agent) | P (today only), F | Checks the agent's `weather_limits`. |

#### TravelModel

| Attribute | Type / units | Read | Write | Notes |
|---|---|---|---|---|
| method | enum: straight_line / roads | P, F | C | Straight line until the first SQ1 result (M6), roads after that *(decided, §2.180)*. |
| detour_factor | factor | P, F | C | 1.3: straight-line distance × this = driving distance. Used only with `straight_line` *(decided, §2.180)*. |
| straight_line_speed | km/h | P, F | C | 40, a placeholder. Used only with `straight_line`. |
| traffic_factor | factor | P, F | C | 1.2 (§2.33). |
| walk_in_time | min | P, F | C | 10. |
| walk_below | m | P, F | C | 500: walk instead of driving. |

| Method | Called by | What it does |
|---|---|---|
| travel_time(origin, destination) | P, F | Minutes, by the configured `method` *(decided, §2.180)*. |

#### Config

| Attribute | Type / units | Read | Write | Notes |
|---|---|---|---|---|
| team_condition | enum, four values | all | C | §2.75, §2.108. |
| drone_count, robot_dog_count | count | all | C | How many exist when the team condition includes them. Default 1 and 1 *(decided, §2.166)*. |
| drone_use | enum: planner_chooses / same_day_only / drone_only_days | P, M | C | §2.100. |
| dog_roles_allowed | set of: scout / parallel / calibration | P, M | C | The jobs the planner may give the dog. Default: parallel and calibration; add scout to turn scouting back on *(decided, §2.179)*. |
| no_drone_owners | set of owner categories | P, F, M | C | No drone flights over their land. Default: federal and park district (Three Rivers) *(decided, §2.191)*. |
| unsearched_land_cover | set of C_NUM codes | P, F, M | C | Search lines of people and dogs skip these public land-cover classes. Default: open lawn, 23211 and 23221; empty = search everywhere *(decided, §2.191, §2.192)*. |
| machine_cost_weights | w_R, w_D | P, M | C | Machine cost in human-hours per operating hour: dog 0.5, drone 0.1 *(decided, §2.105, §2.123, §2.195)*. |
| season_cost_limit | human-hours, machine costs included | P, F, M | C | **The same for every team condition** *(decided, §2.155)*. Default 1,900; about 1,000 and 3,800 are tested *(decided, §2.150)*. The only season budget by default *(decided, §2.183)*. |
| hours_schedule | enum: even / saved | P, M | C | Even (default), or more hours in the good-visibility windows (80 h a week in fall, about 48 h otherwise) *(decided, §2.152, §2.154, §2.171)*. |
| robot_finds_shown_to | enum: crews_and_planner / planner_only / nobody | F, A, P, E, M | C | Who can use the robots' observations (finds and empty searches) during the season. Default: crews and planner. The other two are for the H-T1m test; the final map always uses all records *(decided, §2.177)*. |
| replay_plans_from | run id or none | F, M | C | Executes another run's DayPlans instead of planning (§2.156). Optional *(decided, §2.177)*. |
| copy_robot_trips_from | run id or none | P, M | C | The planner keeps that run's robot trips (day, site, pilot or escort) and plans only the other people's work. For the H-T1m test *(decided, §2.178)*. |

Methods: none. Holds every other setting in this file too; only the run-wide ones are listed.

#### RandomStreams

| Attribute | Type / units | Read | Write | Notes |
|---|---|---|---|---|
| master_seed | int | M | C | R11. |

| Method | Called by | What it does |
|---|---|---|
| stream(name) | W, F, P, E | The random numbers for one component, independent of the others. |
| detection_draw(observer, cell, visit_number) | F | The random number for one detection. The same three inputs always give the same number, so paired seasons stay paired even when the plans differ *(decided, §2.177)*. |

---

## 4. Sampling strategies (§2.68)

The planner chooses **how** each agent searches each site *(decided)*. Every strategy is a pluggable object with one job: produce a planned path from (site, agent type, time budget, inputs such as flags). The field engine then adds realistic deviations (obstacles, slower travel in dense cover, wander, straying) to give the actual path. That part is unchanged from PLAN §3.6.

Draft menu, as first proposed. *(decided, §2.84, §2.86)* v1 has **parallel lines (human transects, drone grid survey, dog transects), random exploration and hotspot-directed**; habitat-guided meander and edge following come later. The drone flies a **lawnmower pattern**: back-and-forth parallel lines, like mowing a lawn. Its preset is called **Grid survey**. The v1 presets are in the table after this one.

| Strategy | Planned path | Good for | Parameters |
|---|---|---|---|
| **Parallel transects** (current default) | Back-and-forth lines along the long axis (the Figure 3 example in `diagrams/overview.html`) | Even coverage; measurable effort | spacing (20 m), orientation, start corner |
| **Random exploration** | Correlated random walk inside the site | A baseline; resembles unstructured walking | step length, turning spread |
| **Habitat-guided meander** | Random walk biased toward likely habitat (public land cover, belief) | Spending time where buckthorn is likely | bias strength |
| **Edge following** | Walk forest and woodland edges first | Buckthorn concentrates along edges (DESIGN L1 note) | buffer width |
| **Hotspot-directed** | Visit flagged points (drone or dog), search a radius around each, then fall back to another strategy | The "scan first, then focus humans" idea behind H-T1 | search radius, order (nearest first / highest confidence first), fallback |
| **Lawnmower pattern** (drone) | Flight lines spaced by camera footprint | Drone pre-scan | altitude, overlap |
| **Robot sweep** | Transects at robot spacing | Robot scan or calibration overlap | spacing |

**v1 strategies and presets** *(decided, §2.85–86; every value is an editable placeholder in config)*. Transects, the drone grid survey and the robot sweep have the same shape, so they share **one parallel-lines path generator** in code. The planner's menu and all results use the **separate preset names** below, so human, drone and dog movement stay distinct in outputs. Strategies are chosen **per agent**, except that **all humans on one team at one site share one preset**: all walk transects, or all check flags first. *(decided, §2.144)* One exception: a robot dog's escort moves as a pair with the dog (both walk transects, or both check flags), so the pair may do something different from the other humans. The exception doesn't apply in the 500 m "works alone" runs.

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

**Open lawn is skipped** *(decided, §2.191, §2.192)*: the planned search paths of people and dogs leave out the public land-cover classes in `Config.unsearched_land_cover`. They may walk across it, and check a reported find on it. Drones aren't affected.

A strategy does **not** change a worker's d or f in v1; it changes only where the worker looks and how much ground is covered *(decided, §2.90; strategy-dependent detection and flag-primed false positives are later settings)*. The planner's fast internal model uses a **coverage curve per (unit, preset)**, computed once before the season from the planned path with land-cover speed factors and no random deviations; each morning it is combined with the current belief, posteriors, finished lines and travel times. Random exploration averages a few walks; Hotspot-directed is estimated at planning time from expected flags. A test compares predicted with actual coverage *(decided, §2.99)*. Human crews follow their strategy by default (compliance setting, 100%) *(decided, §2.115)*.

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
| Pilot / escort | pilots drones if certified (§2.103); escorts robot dogs | needs a pilot | needs an escort beside it (§2.184) |
| Management actions (spray, cut, …) | **later** (§2.20, §2.82) | **no** in v1: spotting only. Spray drones are a possible future capability (§2.82) | no |

### 5.2 Actions with preconditions (derived from the getters)

Every on-site action requires `status == ON_SITE` and the agent's actual position (`World.actual_positions`) inside `current_site` (R2): no action until the agent reaches a parcel (§2.73).

| Action | Who | Preconditions (read) | Effects (write) |
|---|---|---|---|
| travel_to(site) | team | status ∈ {AT_DEPOT, ON_SITE}; enough time left | status = TRAVELING → ON_SITE; time used |
| setup / teardown | drone, dog | on site; escort or pilot present | 15 min (dog); drone 10 min setup, 5 min teardown (§2.102) |
| execute(agent_task) | all | on site; battery > 0; escort or pilot within range (R7) | path, track, reports or flags; energy and hours used |
| flag(point, confidence) | drone (a dog's presence reports act as flags, §2.92) | sensing event | Flag record; visible to teammates' rules (A) |
| react(flags) | human (and dog, Dog hotspot-directed) | rules allow it (flag-reaction level, §2.93); check recorded as a Report with flag_id (§2.91) | reorder own path toward flags, within the AgentTask's time |
| report_absence() | all | visit ending | explicit absence entry (§2.55, §2.92, §2.95) |
| swap battery | drone, dog | batteries left | time cost |
| manage(patch, action_type) | human (later) | action enabled in config; worker allowed to do it (`can_manage`, e.g. herbicide license); species; season | changes truth (patch removed, reduced or regrowing, per action type): needs a dynamic world (T ≠ identity). Action types are a pluggable list, e.g. spray herbicide, cut down plants; all **off in v1** (§2.82) |
| return_to_depot | team | end of plan or out of time | status = DONE |

---

## 6. Requirements (draft, derived from §3)

| # | Requirement | Comes from |
|---|---|---|
| R1 | Planner, Estimator and on-site rules never read hidden values (truth). All truth is in `World`, `Patch` and `ObserverTruth`, and no other class links to them; these three never receive a `World`. An automated test checks both the imports and the objects handed over (§2.161). | §3 Read columns |
| R2 | A field agent senses or acts only when on site and inside the site's geometry. | §2.73 |
| R3 | Only the field engine (or the real-data adapter) writes observation records. | §3.9 |
| R4 | Records are append-only: never edited after being written. New optional fields (e.g. density, height, treatment status) can be added later without breaking existing records *(decided, §2.117)*. | §3.9 |
| R5 | Only the planner writes plans; a DayPlan is fixed once issued. On-site rules may reorder an agent's path within its AgentTask but not change sites or teams. | §2.61, §2.72 |
| R6 | Every DayPlan passes a validator for team rules, budgets, weekly limits, battery, line of sight, no-fly zones and the owner's drone permission (§2.191) before execution. Drone team rules: ≤ 1 drone per team in v1, humans ≥ drones, pilot doesn't search while flying, a pilot can't escort a dog while flying (§2.184), drones outside the ground-robot limits. | §2.9, §2.37, §2.101, §2.162 |
| R7 | A robot dog stays beside its escort; no agent works on days outside its weather limits; a drone stays within line of sight of its pilot, respects the airspace layer and flies only where the owner allows it (`drone_permission`). | §2.78, §2.125–126, §2.159, §2.191, F11 |
| R8 | Hours used are written by the field engine from what actually happened. The planner reads remaining budget. | §3.7 |
| R9 | Agent types, sampling strategies and team conditions are declared in config. A new type (e.g. a different drone, or later an expert whose error rates the estimator already knows, §2.185) needs no changes to the planner or estimator beyond the capability interface. | Flexibility rule (CLAUDE.md) |
| R10 | The field engine can be replaced by a real-data adapter that writes the same records. | §2.26 |
| R11 | All randomness comes from named random streams; a seed reproduces a run. | PLAN §3.10 |
| R12 | The planner picks strategies only from the configured menu; each strategy is a pure function of its inputs. | §2.68 |
| R13 | Management actions (spraying, cutting, …) exist in the interface as a pluggable list of action types, but all are disabled in v1 (static world). v1 drones only spot. | §2.20, §2.82 |
| R14 | Metrics may read everything but write nothing back into the simulation. | §3.1 |
| R15 | The field engine advances in fixed time steps (default 1 minute, a setting). Detection is checked along the whole path covered in each step, and records keep exact times. The clock is separate from the rest of the code, so it can be replaced *(decided, §2.119)*. | F26 |
| R16 | Each run saves at least its records, the final belief and the truth per cell, so that tests and cell-based metrics can change without rerunning, and records can be put through another estimator (§8.4). | §2.110, §2.168 |
| R17 | Every object's properties and their read/write roles are declared in one place, so a property can be added, removed or changed without touching unrelated code *(decided, §2.127)*. Only the rules about hidden truth are checked by the code (R1, §2.182). | Flexibility rule (CLAUDE.md) |
| R18 | Every run has one total cost limit, the same for all team conditions: human hours + machine costs. No plan may exceed what is left of it, and the run states how many drones and dogs it has. | §2.155 |
| R19 | No worker surveys more than `survey_days_per_week_max` days a week, no more than `crew_per_day_max` workers go out per day, and the crew stays within `weekly_hours_plan` and `weekly_hours_max`. | §2.154 |

---

## 7. Diagrams (Mermaid, revised and reviewed 2026-12-29)

Four diagrams: 7.1 and 7.2 are **class diagrams** (what kinds of things exist and how they are linked), 7.3 is a **data-flow diagram** (who reads and writes what), and 7.4 is a **sequence diagram** (one example day, in order).

How to read a class box: the name, then its **main attributes**, then its **methods** (with brackets). Names are exactly those in §3, which has the full lists, types and descriptions. A box without methods only holds data; Mermaid still draws an empty strip there, which the polished HTML version will leave out.

Lines in 7.1 and 7.2: filled diamond = made of (the part doesn't exist without the whole); open diamond = groups things that exist on their own; hollow triangle = is a kind of; plain arrow = uses or points to; dashed arrow = derived link. `<<truth>>` = hidden from the planner, the estimator and the on-site rules (R1); no other class holds hidden values.

### 7.1 Places and truth

```mermaid
classDiagram
  direction TB

  class RoadNetwork {
    nodes
    edges
    edge_travel_times
  }
  class StudyArea {
    name
    clip_area
  }
  class AccessUnit {
    unit_id
    owner_category
    access_permission
    drone_permission
    airspace
    suitability
    landcover_fractions
    visit_history
    finished_lines
  }
  class Block {
    block_id
    neighbors
  }
  class Cell {
    cell_id
    landcover_fractions
  }
  class LandCoverPolygon {
    class_code
    class_name
  }
  class Depot {
    depot_id
    location
  }
  class Organization {
    organization_id
    staff_hours_limit
  }
  class World {
    <<truth>>
    land_cover
    look_alikes
    occupied_cells
    actual_positions
    actual_paths
    patches_in_sight(path, radius)
    patches_in_unit(unit_id)
  }
  class Patch {
    <<truth>>
    patch_id
    diameter
    species
    difficulty
    visible_from_above(date)
  }
  class ObserverTruth {
    <<truth>>
    agent_id
    d
    f
    sight_radius
  }

  AccessUnit --> RoadNetwork : access_node
  StudyArea *-- "1" RoadNetwork
  StudyArea *-- "many" AccessUnit
  StudyArea *-- "many" Block
  StudyArea *-- "many" Cell
  StudyArea *-- "many" LandCoverPolygon
  StudyArea *-- "many" Depot
  Block o-- "5 x 5" Cell
  AccessUnit "1..*" -- "1..*" Cell : overlap fraction
  Organization --> "1" Depot : starts and ends days at
  World *-- "many" Patch
  World *-- "one per agent" ObserverTruth
  Patch ..> Cell : makes occupied
```

### 7.2 Agents, equipment and plans

```mermaid
classDiagram
  direction TB

  class Planner {
    lookahead
    horizon_days
    plan_day(date)
  }
  class DayPlan {
    date
    validate()
  }
  class Team {
    members
    site_tasks
  }
  class SiteTask {
    arrival
    time_budget
    sequence
    dog_role
  }
  class AgentTask {
    area
    start_offset
    time_budget
  }
  class AccessUnit {
    unit_id
  }
  class SamplingStrategy {
    <<interface>>
    preset_name
    planned_path(site, agent, time, inputs)
  }
  class ParallelLines {
    line_spacing
    orientation
    start_corner
  }
  class RandomExploration {
    step_length
    turning_spread
  }
  class HotspotDirected {
    search_radius
    visit_order
    fallback
  }
  class Path {
    planned_points
  }
  class FieldAgent {
    <<abstract>>
    agent_id
    status
    current_site
    speed
    energy_left
    weather_limits
    reaction_rules
    travel_to(site)
    execute(agent_task)
    report_absence()
    return_to_depot()
  }
  class HumanWorker {
    can_pilot_drone
    survey_days_per_week_max
    react(flags)
  }
  class Drone {
    footprint_width
    battery_minutes
    line_of_sight_range
    visibility_table
    setup()
    teardown()
    swap_battery()
    flag(point, confidence)
  }
  class RobotDog {
    profile
    setup()
    teardown()
    swap_battery()
    react(flags)
  }
  class RobotProfile {
    model_name
    battery_minutes
    time_loss_share
  }
  class Organization {
    organization_id
    staff_hours_limit
  }
  class EquipmentPool {
    available_today
  }

  Planner --> DayPlan : writes
  DayPlan *-- "1..*" Team
  Team *-- "1..*" SiteTask : ordered route
  Team o-- "1..*" FieldAgent : members
  SiteTask --> "1" AccessUnit : site
  SiteTask *-- "1..*" AgentTask
  AgentTask --> "1" FieldAgent : agent
  AgentTask --> "0..1" HumanWorker : supervisor
  AgentTask --> "1" SamplingStrategy : strategy
  Path --> "1" AgentTask : route of
  SamplingStrategy <|.. ParallelLines
  SamplingStrategy <|.. RandomExploration
  SamplingStrategy <|.. HotspotDirected
  FieldAgent <|-- HumanWorker
  FieldAgent <|-- Drone
  FieldAgent <|-- RobotDog
  RobotDog --> "1" RobotProfile : profile
  Organization o-- "8" HumanWorker
  EquipmentPool o-- Drone
  EquipmentPool o-- RobotDog
```

### 7.3 Who reads and writes what

Arrows show the direction information flows. Nothing goes from the truth to the planner, the estimator or the on-site rules: only through the field engine, as records.

```mermaid
flowchart LR
  subgraph HID["Hidden truth"]
    T["World: patches, true land cover, actual paths"]
    S["ObserverTruth: true d and f per agent"]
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
  REC -->|own team today, plus open robot finds| A
  PUB -->|land cover| A
  A -->|reorder own path| FE
  REC --> EST
  PUB --> EST
  EST --> BEL
  BEL --> PL
  PUB --> PL
  REC -->|visits, reports, flags| PL
  WX -->|who can work today?| PL
  PL --> DP
  BEL --> M
  T --> M
  S --> M
  REC --> M
```

### 7.4 One day (condition: humans + drone + robot dog)

One example of what the planner can choose, **with flags delivered the same day** (`flag_delay` = same_day; by default they arrive the next workday, §2.187): the drone scans first. Human 1 then checks its flags, while Human 2 and the dog walk transects as a pair (§2.144).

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
  Note over P: also reads budgets, visit history, finished lines,<br/>and who can work in today's weather
  P->>FE: DayPlan (teams, sites, order, presets, time)
  Note over FE,L: Day, in 1-minute steps
  FE->>H1: travel to site 1
  FE->>H2: travel to site 1, with the dog
  Note over D,R: no sensing or action until ON_SITE (R2)
  H1->>D: set up and launch
  Note over H1: can't search while flying
  D->>FE: Grid survey
  H2->>R: set up (can't search meanwhile)
  par during and after the flight, as a pair
    H2->>FE: Transects 20 m
  and
    R->>FE: Dog transects 20 m, next to its escort
  end
  FE->>L: drone visit with footprint, flags, explicit absence
  L-->>H1: open flags (today's, and unchecked ones from earlier days)
  H1->>FE: Hotspot-directed, then Transects 20 m
  L-->>H1: the dog's reports also act as flags
  FE->>L: visits, tracks, reports (some with flag_id), explicit absences
  FE->>H1: next site ... return to depot
  FE->>H2: next site ... return to depot, with the dog
  Note over L,E: Night
  L->>E: all records so far
  E->>B: update belief and posteriors
```

The polished version is `diagrams/system.html` (DESIGN §2.73, §2.141). This file stays the source: when §3 or §7 changes, rebuild that page with `python3 simulation/diagrams/build_system.py` (how: `CLAUDE.md` and the header of the script).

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

*(decided, §2.112)* **Bold** = main hypotheses; H-SQ1c, H-LA, H-S and H-W are supporting. The drone and dog interaction (formerly H-T2) is an extra result of H-T1: the gain of both minus the sum of the separate gains (§2.109). The proposal's claim that human detection varies with density, time and fatigue (formerly H-SQ1b) is not testable in simulation and is left to field data.

| ID | Null H0 / alternative H1 | Kind | How the simulation addresses it | Questions |
|---|---|---|---|---|
| **H-T1** | H0: no difference in map quality between human-only and human-robot teams at equal cost. H1: human-robot teams do better. | **Conditional** | (a) Compare team conditions at **equal cost** (R18) across many paired seasons, on the greedy planner *(decided, §2.160)*. (b) Sweep the assumed robot and drone numbers (accuracy, speed, flight time, canopy effect, dog time loss) one at a time around a central case, plus one two-way grid per robot (dog: speed × time loss; drone: visibility × machine cost), to find the **break-even region**, which is the reported answer *(decided, §2.111, §2.181)*. (c) Vary the buckthorn too, one setting at a time for all four team conditions: how common (5, 10, 40% besides 20%) and how clumped (looser, tighter) *(decided, §2.190)*. Three official tests at the central values only, each against humans only: + drone, + robot dog, + both *(decided, §2.109, §2.181)*. "Dogs don't pay off in forest yet" would be a valid result. | |
| **H-T1m** (mechanism) | H0: using the robots' observations during the season makes no difference to the final map. H1: the gain comes from robots **scanning first** and so directing where humans spend their effort, the same day or later. | **Conditional** | *(decided, §2.160, §2.177)* Seasons in the same world at equal cost (`robot_finds_shown_to`): **normal** vs **hidden from crews and planner until the season ends** (main test); an extra season where only the planner uses them shows how much comes from crews seeing the exact spots. The final map uses all records in every season, so only where people were sent differs. The robots' trips, with their pilot or escort, are copied from the normal season (`copy_robot_trips_from`); only the other people's work is planned anew *(decided, §2.178)*. Mainly a test of the drone, because the dog's scout role is off by default *(decided, §2.179)*. The drone's test also runs in the rarer, commoner, looser and tighter buckthorn worlds; the dog's runs in the usual world first, and in the others only if it shows a clear difference *(decided, §2.193)*. | |
| **H-SQ1a** | Per-worker (d, f) can be estimated without ground truth from overlapping surveys. | Testable | The estimator recovery test (PLAN M6); vary overlap (two or three observers per cell), number of observers and robot presence. A first version runs early, on made-up data without maps (PLAN M0.5, §2.173). Every run reports its overlap (§2.174). Reported three ways: with both mismatch switches off, with **patches that are harder for everyone to find** (`difficulty_spread`), and with **large patches easier to find** (`size_effect`), because a world that matches the estimator's assumptions makes this test too easy. Both on together is an extra test *(decided, §2.151, §2.169, §2.175)*. One more case, **everything slightly wrong**: both switches on, and the estimator's assumed sight radius, patch sizes, GPS error and fall benefit all somewhat off *(decided, §2.189)*. | |
| H-SQ1c | Robot-dog visits that overlap with humans improve the estimates of human reliability (the proposal's "reference to a ground-based robot"). | Conditional | Supporting. Seasons where 0, 25 or 50% of the dog's visits are calibration visits (`calibration_share`, §2.188), at equal cost; compare the error in the estimated human (d, f). The estimator is given the dog's rates as **unknown** (default), **known** or **wrongly known** *(decided, §2.174)*. Depends on the assumed dog accuracy. | |
| **H-SQ3** (proposal) | A reliability-aware planner builds a more accurate map than a perfect-detection planner, **a planner that gives all workers one shared error rate**, or current practice. | Conditional | The shared-rate baseline shows whether *individual* reliability matters *(decided, §2.158)*. The gain depends on how different the workers really are. Sweep the spread of worker rates; with identical workers, no gain over the shared rate is expected. Main score: every planner's records go through the same full estimator after the season, so only where people were sent differs; each planner's own map is also reported *(decided, §2.168)*. | |
| H-LA | Look-ahead beats greedy (DESIGN §2.60). | Testable | Planner comparison within the model. | |
| H-S | Letting the planner choose the strategy beats fixed transects. | Conditional | Depends on the patch model (e.g. edge following only pays if truth is edge-concentrated). Sweep the patch model. | |
| H-W (waiting) | Saving hours for the good-visibility windows beats spreading them evenly. | Conditional | *(decided, §2.152, §2.154)* Same total hours: `hours_schedule` even vs saved. Sweep the strength of the visibility benefit, and run 128 h/week as the most that saving could achieve. | |
| H-SQ2 | Historical data as sensors beats simple aggregation. | Out of v1 scope | Later. | |

### 8.3 Worked example: why H-T1 gives a map, not a yes or no

Made-up numbers, for illustration only. A team has 6 h on a 20 ha woodlot. Walking transects at 20 m spacing and 0.5 m/s covers about 3.6 ha per hour, so a full search takes ~5.6 h.

- **Case A, late October, native leaves down.** A drone flies the site in about 60 min (10 min setup, 40 min of flight on two batteries, one 5 min swap, 5 min teardown) and flags 70% of the patches. Humans go straight to the flags (1.5 h), then search about 60% of the rest by transects (3.5 h). They check most patches directly and find more than transects alone would. **H1 holds.**
- **Case B, leaf-on July, closed canopy.** The same drone flags 15% of the patches, plus several false flags. Humans lose 60 min of flight time and 1 h chasing false flags, and search less ground. **H0 or worse.**

The simulation's honest answer to H-T1 is therefore something like "teams with drones beat human-only teams when the drone's detection under the actual canopy is above about X%, and only in these months". It cannot tell us the real X: that needs field trials, which the simulation can help size.

### 8.4 Testing rules to settle before running (pre-registration)

- **Equal cost** *(decided, §2.76)*. "Better" is compared at equal cost; otherwise adding a robot trivially adds effort. *(decided, §2.105)* Cost = all human hours (piloting, escorting, setup and battery swaps included, counted automatically from what each human does) + w_R × dog operating hours + w_D × drone flight hours. The weights stand only for the machines' own cost (purchase, upkeep), in human-hours; they are editable and swept (e.g. w_R ∈ {0, 0.5, 1, 2, 4}, central value 0.5 for the Go2 (§2.123); w_D ∈ {0, 0.1, 0.25}, central value 0.1 (§2.195)), with w = 0 (only human time counts) as one case. Result: a break-even cost. Money later sets w from prices. **Enforced by one total cost limit per run** (`Config.season_cost_limit`, R18), the same for every condition: a team with robots gets fewer human hours *(decided, §2.155)*.
- **Metric** *(decided, §2.104)*. Primary: end-of-season **priority-weighted Brier score** of the belief map against the truth (0 = perfect). Secondary, reported but not used to decide H-T1: the **same Brier score with every cell counted equally** (if it disagrees with the main score, say so: the result then depends on a few parcels) *(decided, §2.194)*, AUC, share of high-priority patches found, workdays to reach a target accuracy. Scored on **allowed land** (primary); all land as a secondary metric *(decided, §2.106)*. Cells partly on allowed land count by their share of it; binary with a cutoff is a setting *(decided, §2.131)*.
- **Same rules for everyone** *(decided, §2.159)*. Humans, dogs and drones all have weather limits, and all benefit from the good-visibility windows, each with its own strength.
- **Paired seeds.** Every condition runs on the same true worlds and the same worker draws (common random numbers), so differences come from the condition, not from luck. Each detection draw is tied to (observer, cell, visit number), so the same visit gives the same result in every paired season *(decided, §2.177)*.
- **Effect size, not just p-values.** With enough simulated seasons, any tiny difference becomes "significant". Report the difference with an interval, and decide in advance the **smallest difference that matters**. *(decided, §2.110)* It is the improvement humans only would get from 10% more human hours (one extra set of humans-only seasons, with a cost limit of 2,090 instead of 1,900). Each of the three official tests uses a 98.3% interval on the per-world improvement, compared with that bar: above it = meaningfully better, within ± the bar = no meaningful difference (H0), below −bar = meaningfully worse, otherwise unclear. Away from the central values, the difference and its interval are reported without a verdict *(decided, §2.181)*. Paired t-test p-values are also reported. A trial of ~10 worlds fixes the final number of new worlds.
- **Analysis is separate from the simulation** (§2.110). It reads saved outputs only, so tests and cell-based metrics can change without rerunning. Each run must therefore save at least its records, the final belief and the truth per cell.

---

## 9. Order of work for this approach (no code)

| Step | Output | Ends with (for the user to look at) |
|---|---|---|
| D1 | Agent and object catalog (§2) settled | user confirmed the list (F21–F23, §2.80–82) ✔ |
| D2 | Property and access tables (§3) complete | user reviews the tables; R1–R17 updated ✔ (§2.127–137). Reopened 2026-12-29 (§2.145): classes were missing; added and reviewed the same day ✔ (§2.147) |
| D3 | Capabilities, actions and sampling strategies (§4–5) | user picks the v1 strategies and drone model (F1–F14): ✔ (§2.84–103, §2.115–117) |
| D4 | Diagrams: Mermaid finalized, then the polished HTML; a 1–2 page plain-language overview (§2.118) | user reviews the diagram and the overview. Diagrams changed again on 2026-12-29 after the design feedback (§2.150–164) |
| D5 | Hypotheses and testing rules (§8) | user agrees on H0/H1 wording, metric, equal-cost rule (F15–F20) ✔ (§2.104–113) |
| D6 | Re-derive PLAN.md components and milestones from the spec | user approves the new build order; then the user updates the proposal (§2.113). Order decided (§2.172); milestones drafted in PLAN §5 on 2026-12-29, to be approved; PLAN §3 still to do |
| then | M0 … (PLAN.md §5, revised) | as before: only when the user says to start |
