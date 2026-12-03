# Ptarmigan

![A 3D map of the Chamonix valley with favorable rock ptarmigan habitat in green, present day](docs/images/ptarmigan-habitat-present-atlas-mont-blanc.gif)

*Map: Atlas Mont-Blanc (CREA Mont-Blanc), used for educational purposes.*

You are a rock ptarmigan above Chamonix, living through what people and a warming climate do to your ground from 1850 to 2100.

Process page for the Hello World final project (SVA MFA Interaction Design, Fall 2026). Milestones: proposal and spike (Nov 23), prototype on the real Col de Balme terrain (Nov 30). Next: dry run Dec 7, final presentation Dec 14.

> Parts marked **Caitlin:** are mine to write. Everything else is drafted from the project files and checked against them.

---

## 1. Proposal

### One-sentence core
You walk one slope as a ptarmigan while 250 years pass, and you feel your ground shrink and change because of what people build, abandon and warm.

### The idea
An explorable 3D world at Col de Balme, a high pass at the head of the Chamonix valley, with the Mont Blanc massif and its glaciers rising beside it (draft setting). Where a record comes from somewhere nearby rather than the pass itself, the scene names the place. You are the bird. A clock runs from 1850, when the Mer de Glace was at its Little Ice Age maximum, to 2100. As it runs, the treeline climbs, snow arrives later and leaves sooner, the glacier beside you pulls back, and people leave their marks: herders' huts and walls, then trails, refuges, crowds of hikers and tents. The main story is human impact (land use, trails, refuges, thru-hiking) together with climate change. The first UTMB in 2003 is called out along the way, as the moment the race arrives on these trails.

### Why this matters to me
As someone who has lived in mountainous places and been fortunate enough to visit places like Mont Blanc, I have begun to notice the changes in the natural world and how we as humans have directly contributed to them. I decided to focus on the Chamonix Valley because it is a very special place for me. I've never felt the level of awe I felt staring up at that towering giant. I have been fortunate enough to visit several times: a surprise first visit in 2019, hiking the Tour du Mont Blanc (TMB) in 2024, and racing OCC in 2025. The valley has felt the rise in popularity of both of those. I see them as things any endurance athlete and lover of the natural world should experience, but I also recognize my own contribution to the degradation of this special place.

My vision is an immersive experience of how the valley has changed over time, for natural and human-caused reasons. In my research I found alarming numbers for the rock ptarmigan. CREA Mont-Blanc projects the bird could lose about 60% of its habitat in the massif by 2050 and over 90% by 2090 (S1). The birds are already declining: the Contamines-Montjoie nature reserve, where the TMB crosses the Col du Bonhomme, reports a marked decline since its counts began in 2008, with 41 adults and no broods in 2025, compared with 5 broods in 2022 (S18). Nearby, in the Italian Alps about 100 km east of Mont Blanc, calling males fell from 7.52 to 2.63 per km² between 1997 and 2012 (Imperio et al. 2013, S46). I focus on that bird in this exploration. I have created agents to help me understand the history, environment and environmental impacts of the area, and I have tasked agents to help me build the experience in Blender and Three.js.

### Who it is for
- Runners of the UTMB
- Hikers of the TMB
- Skiers, including those who do routes like the Haute Route
- Also anyone, to bring awareness

Why: so we can recognize our impact and visualize the changes we've caused through our own action and inaction.

### Who can help test it
- Experience: classmates at the Nov 30 and Dec 7 crits, and runner friends.
- Facts: no outside experts this term. Facts are checked against published sources (checker agent, `reviews/checks/`). The expert agents are research personas, not real validation, so this stays a known limit.

### Core experience (sequence)
| # | Moment | What you see and do |
|---|---|---|
| 0 | Opening | The view starts wide: the whole Mont Blanc massif seen from the Chamonix valley. It zooms in to one slope and one bird. At any point you can zoom back out to see the whole massif, then return to the bird. Since the Nov 30 prototype this is the real Col de Balme ground (official elevation and aerial photos), not a code-made range. |
| 1 | 1850 | You arrive as the bird on wide open alpine ground below the massif, with the glacier right beside you, long and close. Snow lies late. Herders' huts and stone walls below. |
| 2 | Living there | You walk your territory and do the bird's daily tasks. Which tasks: to be decided for the prototype (candidates: feeding, snow roosting, raising a brood), each checked against sources. |
| 3 | Time runs | The clock moves at 5 years per minute on its own, like an installation, and loops from 2100 back to 1850. Pastures empty and the forest climbs. Trails and refuges appear, then more feet and tents. Scrubbing is only a hidden demo control (in the prototype: year controls folded into the About drawer). Choosing a starting era is not built. |
| 4 | 2003 | The first UTMB passes below. A callout marks the race's arrival: runners now circle the massif every summer. |
| 5 | Today (2026) | The clock pauses. You choose the future: **strong climate action** or **business as usual**. If nobody chooses in about 30 seconds, it picks, alternating each loop. |
| 6 | The future | Climate follows the projection for the path you chose, labeled with its emissions pathway. On the action path, land care (repaired trails, booked refuges, protected ground) is shown as "a possible future", not a forecast. |
| 7 | 2100 | To be decided once the daily tasks are designed. |

People appear mostly as their traces (huts, walls, paths, tents, refuges), with two exceptions decided on Nov 29: hikers taking a break at the refuge, and Swiss soldiers resting on the pass during WWII. Farm life is shown through the animals and things (see `docs/decisions.md`).

### Storyboard (from the spike)
Screenshots of the spike scene, in order. Everything shown is a stand-in: code-made slope, bird and mountains, and placeholder heights. The history markers are sourced.

| | |
|---|---|
| ![Wide opening over the stand-in Mont Blanc range](docs/storyboard/1-opening-1850.png) | **1. Opening, 1850.** A wide view of the range with your slope below the glacier. A red marker shows where you are, then the camera glides down to the bird. |
| ![The bird on its slope in 1850](docs/storyboard/2-bird-1850.png) | **2. You are the bird, 1850.** Forest below you, your habitat band (amber) above, a single narrow trail. |
| ![1951 with the Tour du Mont Blanc marker](docs/storyboard/3-tmb-1951.png) | **3. People arrive, 1951.** History markers appear as the clock passes, here the Tour du Mont Blanc being waymarked (S24). |
| ![The future choice at 2026](docs/storyboard/4-choice-2026.png) | **4. Today, 2026.** The trees have reached you and the trail is braided. The clock stops: you choose a future. |
| ![Wide view in 2100, business as usual](docs/storyboard/5-wide-2100.png) | **5. 2100, business as usual.** Pulled back to the whole range: forest has climbed over your old ground and the band has shrunk toward the top. |

### Prototype (Nov 30)
Screenshots of the prototype on the real ground. The bird is still a stand-in and every number drawn by year is a placeholder.

| | |
|---|---|
| ![Wide view over Col de Balme to Mont Blanc, 1852](docs/storyboard/prototype-1-wide.png) | **Wide view.** Real elevation and aerial photos. A one-line history note appears as the clock passes a dated event, with "Read more". |
| ![Close behind the bird with the habitat band on](docs/storyboard/prototype-2-bird-band.png) | **As the bird.** The year and your height sit in the corner. Press B to show your habitat band close up; a key explains it. |
| ![The About drawer open](docs/storyboard/prototype-3-about.png) | **About this scene.** What is real, this year's numbers with their labels, history so far with sources, demo year controls and credits. |

**Caitlin:** prototype prediction, what happened with the tester, and what you take from it.

### How the world tells you what is real
Every value in the scene carries one of these labels, and the viewer can see which is which.

| Label | Meaning |
|---|---|
| measured | Observed in a published record |
| reconstructed | Rebuilt by scientists from tree rings, old maps, paintings or texts (study named) |
| projected | From a climate model, with emissions pathway and study named |
| scenario | A hopeful land-use future built from real precedents, shown as "a possible future" |
| placeholder | A stand-in while building |
| missing | Not found yet, shown as unknown |

---

## 2. Scope and plan

### Priorities (draft, Caitlin to re-rank)
| Priority | Item |
|---|---|
| Must | The 2003 UTMB callout; walkable bird on real terrain; a running clock from 1850 to 2100 with a choice of starting era; daily tasks that get harder over time (feed, roost in snow, raise a brood; draft); treeline, snow and habitat band driven by `data/data.json`; the choice at today; every value labeled |
| Should | A temperature inversion (a sea of cloud filling the valleys) to hide the edges of the world (draft, from Caitlin's spike notes); opening zoom and zoom-out on real Mont Blanc terrain seen from the Chamonix valley (prototype, Nov 30; the spike has a stand-in version); human traces that change over time (huts, walls, trails, refuges, tents); glacier front; short text markers for key events; stylized bird with a walk cycle |
| Nice | Sound; seasons and weather; ptarmigan molt; validation by CREA Mont-Blanc |

### Stopping point
The core loop works end to end at the pass: walk, do the daily tasks, the clock runs, you choose at today, and treeline, snow and habitat change from real labeled data. Anything after that is craft, not new features.

### One possible cut
Human traces become a few fixed props that switch on by year, instead of trails that wear and recover.

### Components map
```mermaid
flowchart LR
  R[research/\nfindings + sources log] --> E[Expert reviews\navian, environment, history]
  E --> D[data/data.json\nevery number + its label]
  G[Official map data\nIGN, swisstopo, Copernicus, OSM] --> T[world/source/terrain\nGDAL + Blender scripts]
  T --> B[world/exports\nterrain.glb + height grids]
  B --> W[web/ Three.js scene]
  D --> W
  C[jsDelivr CDN\nThree.js 0.160] --> W
  W --> P((Player\nwalks, zooms, chooses a future))
  P -->|position, zoom, band toggle, chosen future| W
```

| Part | Tool | Data or state | Who |
|---|---|---|---|
| Terrain | GDAL, Blender, glTF | `world/exports/terrain.glb` and `terrain_heights/`, built by `world/source/terrain/` (run order in its README) | world-builder work, Caitlin approves |
| Props, bird | Blender, glTF | `bird.glb` (not built yet; the bird is a code-made stand-in) | world-builder agent, Caitlin approves |
| Every number the scene uses | JSON | `data/data.json` (format in `data/README.md`) | data-scientist agent |
| Scene, walking, camera, clock, choice | Three.js | current year, bird position, chosen future, clock running or paused | engine-developer agent |
| Facts and sources | Markdown | `research/findings/`, `research/sources-log.md` | researcher agent; avian, environmental and historian agents review |
| Checks | Markdown | `reviews/` | checker and code-reviewer agents |

### System map (where each piece runs)
Two lanes: I direct Claude to build on my Mac, with my OK at every commit, push and tag; players only touch the finished game, and Claude never runs while someone plays. The starred box is the key interaction. Thick arrows are my approval gates; the dotted box is kept off for now.

```mermaid
flowchart LR
  subgraph Build[Build lane: Claude runs only here, while building]
    direction LR
    YOU[You, Caitlin\ndirect, decide, approve\nin the Claude app] -->|you direct| CP[Claude project\ncoordinator and threads\nagents draft and review]
    CP -->|Remote Control| SES[Session on my Mac\nClaude Code, local tools\nGDAL, Blender, Chrome]
    SES -->|edits files, runs scripts| DIR[~/Desktop/ptarmigan\ncode, data, terrain files\nmap data downloaded here]
    DIR ==>|commit, my OK| CHK[Pre-push check\nchecks/check.mjs\nstops a failing push]
    CHK ==>|push and tag, my OK| GH[GitHub\nmain, world-balme\ntag hello-world-week11]
  end
  subgraph Play[Play lane: no Claude, no accounts, nothing saved]
    direction LR
    PL[Player\nwalks as the bird] -->|keys, zoom, B, choice| GAME[★ The game, in a browser\nkey interaction: walk while\nthe years change the land]
    SRV[Local server\npython3 -m http.server] -->|serves files| GAME
    CDN[jsDelivr CDN\nThree.js 0.160, Draco] -->|loads Three.js| GAME
    HOST[Online hosting\nnot set up: runs from my Mac for now]
  end
  style HOST stroke-dasharray: 5 5
  style GAME stroke-width:3px
```

### Source provenance
Every number comes from a logged source (145 so far in `research/sources-log.md`) or is marked `missing`. Main sources:

| Layer | Source | Years |
|---|---|---|
| Glaciers | Mer de Glace and Bossons reconstructions (Nussbaumer et al.), WGMS records | 1570 to 2024 |
| Snow | Juniper ring reconstruction (Carrer et al. 2023), CREA Mont-Blanc snow season | 1400 to about 2018 |
| Temperature | HISTALP | 1760 on |
| Treeline | CREA Mont-Blanc (about +60 m since the 1950s) | 1950s to 2017 |
| Ptarmigan | CREA projection, Swiss elevation studies, Imperio et al. 2013 | about 1984 to 2090 |
| Futures | Dumont et al. 2025, Verfaillie et al. 2018 (emissions pathways named) | to 2100 |
| Land use and trails | Trail restoration reports, TMB history, refuge history, reservation news, IGN aerial photos 1952 to 2023 | 1740s to 2026 |
| Terrain and aerial photos | IGN RGE ALTI, LiDAR HD and BD ORTHO; swisstopo swissALTI3D and SWISSIMAGE; Copernicus GLO-30; OpenStreetMap outlines | photos flown 2017 to 2025 |

Known gaps: no published treeline or habitat reconstruction for Mont Blanc before the 1950s. The CREA ptarmigan projection names no emissions pathway, so the bird's strong-action future is `missing` for now. Treeline rise is partly people leaving the pastures, not climate alone.

### Resource needs
- Terrain: built on my Mac from IGN, swisstopo and Copernicus elevation data and aerial photos (about 5 GB of raw downloads, kept out of git). Three levels of detail: 2 m near the pass, 10 m for the home slopes, 40 m for the far massif.
- Blender and a browser. No paid services.
- **Caitlin:** anything else (time, help, hardware).

---

## Process and evidence

### 3. Small experiment (spike)

Full record: [`docs/spike.md`](docs/spike.md)

| | |
|---|---|
| Question | Does walking a ptarmigan through a shrinking world feel more personal than seeing the same change on a chart? |
| Why this is the riskiest unknown | The whole project rests on embodiment doing something a chart cannot. If it doesn't, a data visualization would be the better form. |
| Prediction (written before trying) | I actually had no idea it was going to make a scene. But had I known that, I had an image of a much more flat slope with the mountains rising above it. I expected it below the glacier. I expected there to be trails built and things like refuges appearing. |
| Setup | Three.js scene with a stand-in slope and bird, keyboard walking, and a clock from 1850 to 2100 (5 years per minute, scrubbable, choice at 2026) that moves treeline, snow and the habitat band. An opening glide and a zoom-out (scroll or Z) show a code-made, labeled stand-in Mont Blanc range with the slope below a glacier. A first human-impact layer: a trail that goes single, widened, braided, or restored (as "a possible future"), a stand-in herder's hut and refuge with no people, and sourced history markers (1821, 1852, 1860, 1901, 1950 to 1952, 2027 planned). All values are placeholders, labeled on screen. Only the checker agent ran (labels and placeholders): passed with no blockers, report in `reviews/checks/2026-11-23.md`. |
| Actual result | Surprise of something being already interactive. The scene above was very weird to me - I have no idea what is receding. The edge of the world runoff was also strange. |
| Prediction, round 2 (zoom-out and human layer, written before trying) | I predict a view across the valley - and as time passes and you zoom out you can also see those changes. Well. I don't predict, but that's what I am envisioning eventually. After the first render I saw, I don't expect anything detailed - I did not give it any reference images and we will do the real world building in Blender. I expect the bird to move the same as before and the trees to be the same. I hope to see paths and refuges appear as we talked about before. |
| Actual result, round 2 | Better than expected! Definitely needs some work, but I liked the points in history along the way. It is still very steep but better. |
| What it did and did not establish | The spike did show a visible change. It's slow enough if you are in the experience but I think the timeline being so obvious makes you just want to scrub it rather than experience it - so I would want that to be a less obvious interaction. |
| Next decision | Yeah flattening the slope is a big one I'd like to see - where he's more on top of a pass with the mountain rising further beside him. The change needs to be more realistic. And I would like to consider little tasks for the ptarmigan in the experience (or daily things they do) and how the changes make those tasks harder and harder as time passes. |
| Still uncertain | clarity: it was a strange color choice so I wasn't sure what the spike was trying to show as receding.<br>pacing: I want it to be an experience you get into as a bird but the changes to be subtle<br>terrain: flatter is easier to view on a screen but also better to create a scene.<br>realism: that gets better with changes we will make in Blender and Three.js, so I am not worried.<br>tasks: we will see if that matters. I have to see it and interact with it to have an opinion on that.<br>data vs view: we will see!<br>World's edge: I think a good way around this is an inversion, which the region is known for! |

---

## 4. Handoff

### Source and version
- Repo: https://github.com/cstandifer/ptarmigan. This version is tagged `hello-world-week11` (prototype on the real Col de Balme terrain, 2026-11-30): https://github.com/cstandifer/ptarmigan/tree/hello-world-week11
- Earlier: `hello-world-week10` (proposal and spike, 2026-11-23): https://github.com/cstandifer/ptarmigan/tree/hello-world-week10
- Plain files, no build step: `web/index.html` plus `web/src/*.js` (one job per file). Three.js 0.160.0, pinned from jsDelivr through an import map.
- Terrain: `world/exports/terrain.glb` (about 34 MB) and `world/exports/terrain_heights/` (height grids the bird walks on), made by the scripts in `world/source/terrain/`.
- Data: `data/data.json` is still in spike mode. Every value is `placeholder` with round numbers and the note "spike stand-in". `habitat_share` is left `missing` on purpose. The shape for the two futures is in `data/methods.md`.

### How to run it
1. In Terminal: `cd ~/Desktop/ptarmigan`
2. Run `python3 -m http.server 8000`
3. Open http://localhost:8000/web/ in Chrome or Safari. It must be served this way because it loads `data.json` and the terrain. It needs internet on every load, for Three.js. The first load pulls about 50 MB of terrain.
4. Press Control+C in Terminal to stop.

| Control | Does |
|---|---|
| Arrows or WASD | Walk |
| Shift | Run |
| Mouse wheel or Z | Zoom out to the wide view and back |
| B or "Show habitat band" | Keep the habitat band visible close up |
| "About this scene" | Open the drawer: what is real, numbers and labels, history, credits, demo year controls |
| Escape | Close the drawer |
| Space | Pause or resume the clock (hidden demo key) |

The clock runs 5 years per minute, pauses at 2026 for "Strong climate action" or "Business as usual" (picking one after about 30 seconds if nobody does), and loops from 2100 back to 1850. Full file map and what was tested: `web/README.md`. Checker reports: `reviews/checks/2026-11-23.md`, `2026-11-29-terrain-build.md`, `2026-11-29-web-terrain.md`.

### How to inspect
| To see | Open |
|---|---|
| Every number and its label | `data/data.json`, format in `data/README.md` and `data/methods.md` (includes `trail_condition` and `events`) |
| Where each fact came from | `research/sources-log.md` |
| Research and expert reviews | `research/findings/`, `research/reviews/` |
| Rules every agent follows | `CLAUDE.md` |

### Human roles
- **Caitlin Standifer:** director. Owns the story, the look, the voice and every approval. Writes the prediction, observations and personal sections. Approves at three gates (data in, world blockout, each playable build).
- Real-world fact checking (for example CREA Mont-Blanc in Chamonix) is a human step. Not planned this term for lack of time; a known limit.

### Support needs
**Caitlin:** Catching blind spots on what I am designing. I have reviewers and agents, but am I missing anything? Are there ways to prompt the design to make it more efficient and accurate the first time around? And to make all changes after that cleaner, so any human could look at them and understand the changes I ask for?

### AI role and credits
AI helps develop the software and research. It does not run inside the experience.

- **Claude (Anthropic)** via Claude Code: planning, research, writing drafts of docs and code.
- Seventeen agents defined in `.claude/agents/`. Builders and reviewers: researcher, avian-expert, environmental-scientist, historian, data-scientist, world-builder, engine-developer, experience-designer, checker, code-reviewer. Advisory review seats adapted from the Hello World agent library (read only): skeptic, ux-researcher, visual-designer, accessibility-advocate, privacy-ethics-officer, producer, game-designer. The expert agents are **research personas, not real experts**. Their reviews are not expert validation.
- Agents propose and build. Creative decisions and approvals are mine.

### Source credits
All sources, links, access dates and licenses: `research/sources-log.md`. Papers are cited for facts and numbers only; no text is copied. Conceptual reference: James Bridle, *Ways of Being* (2022).

Code library: Three.js 0.160.0 (MIT license). Treeline, snow and habitat values are still placeholders; the history markers are sourced (see `research/sources-log.md`).

Terrain data: IGN (Licence Ouverte 2.0); ©swisstopo; produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved (the full notice and liability sentence are shown in the scene's About drawer); © OpenStreetMap contributors (ODbL). Details: `world/source/terrain/credits.json`.

Forest, scrub and forest limit data: IGN, BD CARTO État-major (S236) and BD Forêt v1 and v2 (S276, S250; Licence Ouverte 2.0, S277), and OCS GE (S183, S279; licence still to confirm in the log); ©swisstopo, swissTLM3D (S182); Swiss Federal Statistical Office (BFS), Arealstatistik (S274, S275; licence still to confirm in the log); Swiss Federal Office for the Environment (FOEN/BAFU), upper timberline model (S293) and NFI vegetation height model, lidar (S294), both opendata.swiss open use with source credit.

Tree models (CC BY 4.0, credit required; modified for the scene: slimmed, rescaled, some foliage pictures replaced or left out, and rendered to flat far cards; see `world/source/trees/SKETCHFAB_CREDITS.md`):
- This work is based on "Larch tree" (https://sketchfab.com/3d-models/larch-tree-d027dae8c92544d79b946edcea98deca) by Georgeous (intice184) (https://sketchfab.com/intice184) licensed under CC-BY-4.0 (http://creativecommons.org/licenses/by/4.0/). S288.
- This work is based on "Realistic HD Norway spruce (1/43)" (https://sketchfab.com/3d-models/realistic-hd-norway-spruce-143-74b108c677bc4f3ea1dbe071a4ec40de) by PlantCatalog (https://sketchfab.com/PlantCatalog) licensed under CC-BY-4.0 (http://creativecommons.org/licenses/by/4.0/). S289.

Shrub textures: ambientCG Leaf Set 024, Leaf Set 022 and Bark 005 (CC0 1.0; S290 to S292).

### Privacy check (initial)
- Runs locally and collects nothing: no personal data, no accounts, no tracking.
- No real people appear; humans are shown only through traces.

### Accessibility check (initial)
- Keyboard only, no mouse needed. Space pauses the clock.
- Status is shown in words (a dashed PLACEHOLDER tag), not color alone.
- A line along the bottom always says the numbers are placeholders and the bird is a stand-in. The About drawer lists every number with its label; the keys for the treeline and band colours say they are placeholders; the future choice says both futures have no study yet.
- Not yet done: screen reader narration of the world, a reduced-motion setting, color contrast testing, phone layout.

---

## Using this folder with Claude Code
1. Open this folder in Claude Code. It reads `CLAUDE.md` automatically.
2. The agents in `.claude/agents/` are available by name. Ask for one directly, for example:
   - "Use the researcher to find the ptarmigan's elevation range on Mont Blanc."
   - "Have the avian expert review today's findings."
   - "Run the checker and code reviewer before I approve this build."
3. Approve at the three gates in `CLAUDE.md` before work moves on.

| Folder | What |
|---|---|
| `docs/` | Spike write-up, proposed edits, handoffs |
| `research/` | Findings, expert reviews, sources log |
| `data/` | `data.json` and its format |
| `world/` | Blender files and exports |
| `web/` | The Three.js scene |
| `reviews/` | Checker and code reviewer reports |
