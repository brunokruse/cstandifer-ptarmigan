# Changelog

What changed and why, in plain language. Newest first. One line per change; the git commit has the details.

## 2026-12-05
- Snow: near the pass, patches at or above 2,300 m stay snow up close (no grey gravel, grass or stones on them) and lower ones are painted out; farther out, patches below 2,700 m are painted out and pale grey ground on gentler slopes is darkened so it no longer reads as snow. Pale grey blotches on meadow below 2,300 m are painted with the grass around them. The paint now comes only from darker ground nearby, so painted-out patches no longer look like dirty snow (`research/findings/2026-12-07-fill-fix.jpg`). Mountain faces are unchanged. New `world/source/terrain/snow_patches.py` and four pictures in `world/exports/terrain_heights/`. Before/after: `research/findings/2026-12-05-snow-before-after-v2.jpg` (the first try, with toned mountains, is `...-before-after.jpg`).

## 2026-11-29
- Avian review of the Mont Blanc ptarmigan findings (`research/reviews/avian-2026-11-25.md`) with its checker report (`reviews/checks/avian-2026-11-25-check.md`).
- `data/data.json` home ground now says Col de Balme. Decision: numbers with no stated method and general species descriptions stay in the notes, not in `data.json`.

## 2026-11-25
- Research: rock ptarmigan in and around Mont Blanc (`research/findings/2026-11-25-mont-blanc-ptarmigan.md`), sources S57 to S75, Novoa et al. 2014 saved in `research/sources/`.
- Decisions: the bird's world in vertical layers (low ground to watch change, the pass as home, the Tour moraines in late summer), and human changes as time markers that move the bird. Molt left open.

## 2026-11-23
- Class checks from the week 11 kit: `checks/check.mjs` (6 checks, all pass), a `pre-push` hook that blocks pushes with uncommitted work or failing checks, and a GitHub workflow that runs the checks on every push. `.env` added to `.gitignore`; README now has a `## Process and evidence` section over the spike record. Removed leftover `docs/agents-staging/`.
- Branch rule in `CLAUDE.md` and `docs/decisions.md`: big or risky changes go on short branches and merge into main when Caitlin says they are good; small edits go straight to main. Week 11 class kit copied to `course/` (ignored by Git, course material).
- Added working modes (`docs/modes/`) and the standing rule in `CLAUDE.md`: an overview and Caitlin's OK before any work.
- Added seven advisory review seat agents (skeptic, UX researcher, visual designer, accessibility, privacy and ethics, producer, game designer). The experience designer now hands moment-to-moment feel to the game designer.
- Added `docs/decisions.md`, this changelog and `docs/brief-template.md`, so every change is easy to follow.
- Added the experience designer agent.
- Engine developer rules: the scene now loops back to 1850, a visitor picks the future at 2026 (or it alternates), and the timeline is less visible. Pace 5 years per minute. Not built yet.
- `CLAUDE.md`: home ground set to Col de Balme, team table and folder map updated, and a pointer to the decision log. The project paragraph is out of date and marked for Caitlin to rewrite.
- README: proposal, audience, testers, storyboard, spike results and support needs filled in. Tagged `hello-world-week10` for the Nov 23 milestone.
- Spike scene (`web/`): stand-in slope, bird, mountains and glacier; opening zoom-out; trail, hut, refuge; sourced history markers; clock at 5 years per minute. Every height is a placeholder.
- Checker report for the spike: pass, no blockers (`reviews/checks/2026-11-23.md`).
- Research: Col de Balme findings and sources S52 to S55.
