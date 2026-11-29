# Decisions

Every project decision, newest first. Agents read this after `CLAUDE.md`. When this file and an older doc disagree, this file wins.

| Date | Decision | Why | Replaces | Decided by |
|---|---|---|---|---|
| 2026-11-29 | Agency estimates with no stated method (for example Valais about 3,200 pairs, S57) and general species descriptions (for example white plumage early November to late March, S75 p.6) stay as background in the research notes, not as values in `data/data.json` | (reason not given; Caitlin to add) | | Caitlin |
| 2026-11-25 | Vertical layers for the bird's world. Below about 2,000 m (alpage, treeline, lift base): the bird explores and the player sees change. The pass and slopes up to about 2,450 m: home ground for feeding, nesting, the brood and winter roosts. The Glacier du Tour moraines, 3 to 4 km away and 2,500 m and up: the late-summer retreat, with the glacier in view. The moraines are never shown as a rescue | "Especially if the bird can explore lower reaches and the player can see the changes that happen at the pass level. Then the bird can travel higher where actual activities happen." Avian check: nests 2,050 to 2,450 m and winter sites around 2,200 m (S75), so the pass itself is home ground | | Caitlin |
| 2026-11-25 | Human changes are markers in time that shift where the bird lives from then on (for example, after lifts arrive the bird's winter ground pulls away from the lift line), not events played inside a year. Bird reactions to skiing are labeled "Flaine, Haute-Savoie" (S75). Balme lift dates from S84; no start date found for avalanche blasting at Balme | "Time goes so fast in the game though - we won't be able to represent a year, with molting and specific events like blasting. We can make when something like blasting begins though and how the bird moved away." | | Caitlin |
| 2026-11-25 | Molt (seasonal plumage) is still open. Idea on the table: plumage matches the season on screen | "We will see about molting" | | Caitlin (open) |
| 2026-11-23 | Big or risky changes (new mechanic, terrain or world, timeline rework) go on a short branch named for the change and merge into main in slices once Caitlin says it is good. Small safe edits go straight to main. Claude always says which branch we are on and which branch or main each commit goes to | "Since we just learned about it today" (week 11 class kit) | Committing everything straight to main | Caitlin |
| 2026-11-23 | Claude gives an overview and waits for Caitlin's explicit OK before any work. Class working modes saved in `docs/modes/`: Director by default, plus research-first, reviewer, scribe, orchestrator, and a light tutor that is off by default | Caitlin is the director; work had sometimes started before she agreed | Telling her the plan without waiting for a yes | Caitlin |
| 2026-11-23 | Add seven advisory review seats from the course agent library: skeptic, ux-researcher, visual-designer, accessibility-advocate, privacy-ethics-officer, producer, game-designer. Game designer owns moment to moment as the bird; experience designer owns the decades and which tasks exist | Catch blind spots before each build | Experience designer owning the core loop | Caitlin |
| 2026-11-23 | Changes are recorded here, in `CHANGELOG.md`, and as one git commit per change. Requests use `docs/brief-template.md` | So anyone can follow what changed and why | Decisions living only in chat | Caitlin |
| 2026-11-23 | Add an experience designer agent (`.claude/agents/experience-designer.md`) | No one owned immersion, pacing and why people keep playing | | Caitlin |
| 2026-11-23 | It runs like an installation: plays on its own, people come and go, 1850 to 2100, then loops back to 1850 and invites the visitor to zoom in | Visitors drop in at any moment | "Never loops"; choosing a starting era | Caitlin |
| 2026-11-23 | At 2026 a visitor picks the future. If nobody answers in about 30 seconds, it goes on, alternating strong action and business as usual each loop | Keeps it running and still gives visitors the choice | Clock waits for a choice | Caitlin |
| 2026-11-23 | The timeline should not feel like a scrubber to play with. Scrubbing stays only as a hidden key for demos | Spike: an obvious timeline makes you scrub instead of experience | Visible year slider | Caitlin |
| 2026-11-23 | Home ground: Col de Balme. Ptarmigan data from Col du Bonhomme (S18) and the Italian Alps (S46) is shown with its own place names, never as Balme | Best view of the massif and Glacier du Tour; no local bird data exists at Balme | Below the massif and glacier (unnamed); before that Lac Blanc | Caitlin |
| 2026-11-23 | Flatter home ground, on a pass, with the mountain rising beside it. Change must look more realistic | Spike round 2: still very steep | Steep stand-in slope | Caitlin |
| 2026-11-23 | Daily tasks for the bird that get harder over time. Which tasks: to be decided (candidates: feeding, snow roosting, raising a brood) | Gives the player a reason to stay and feel the change | | Caitlin |
| 2026-11-23 | The 2100 ending is decided after the daily tasks are designed | The ending depends on the tasks | | Caitlin |
| 2026-11-23 | Audience: UTMB runners, TMB hikers, skiers (Haute Route), and anyone, to bring awareness | | Open question | Caitlin |
| 2026-11-23 | No outside expert validation this term (time). Facts are checked against published sources | Time | Asking CREA Mont-Blanc | Caitlin |
| 2026-11-23 | Clock pace 5 years per minute | 10 felt too fast | 10 years per minute | Caitlin |
| 2026-11-23 | Opening wide view of the range, then glide down to the bird; zoom out any time | Perspective of the whole valley | | Caitlin |
| 2026-11-23 | First human-impact layer: trail that widens and braids, hut and refuge, sourced history markers | Human impact is the main story | Climate only | Caitlin |
| 2026-11-23 | Spike runs the checker only, no code review | Spike, not a build | | Caitlin |
| 2026-11-23 | Timeline 1850 to 2100. Early years use published reconstructions, labeled `reconstructed` | Earliest usable data | 2003 to 2090 | Caitlin |
| 2026-11-23 | At today the player chooses strong climate action or business as usual | Hope without mislabeling a choice as a forecast | | Caitlin |
| 2026-11-23 | New status `scenario`, shown as "a possible future", for hopeful land-use futures | Keep scenarios apart from projections | | Caitlin |
| 2026-11-23 | Main story is human impact plus climate. UTMB 2003 is a small personal marker | | UTMB as the clock | Caitlin |
| 2026-11-23 | People appear only as traces (huts, walls, paths, tents), no figures | Time; respect | | Caitlin |
| 2026-11-23 | Historian agent added | Human history needs its own reviewer | | Caitlin |
