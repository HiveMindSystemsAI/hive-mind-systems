# Botany -> Biological Systems -> RSI Codes (brainstorm research)

Ray's direction, 2026-12-17: crew brainstorm fly free, research how
botany of plants ties into biological-systems solutions and strategies,
create new RSI codes from brainstorming together, learn how the
universal design network is connected.

**Labels:** every mapping below is a *hypothesis / design analogy*.
None is a biological claim, a cure claim, or clinical guidance.
Crew lane assignments are DRAFT prompts for crew review — not answers
received from those members. Exact gate decides; Ray picks.

## The universal design network (pattern level)

Plants, RNA, rivers, lungs, lightning, leaf veins, mycorrhizal fungi,
and the internet share recurring network motifs — this is pattern
recognition, not proof they are the same system:

- **Branching / fractal distribution**: leaf veins, roots, bronchi,
  river deltas, RNA stem branching. One trunk, many tips, redundancy.
- **Gradient following**: phototropism (light), chemotaxis, root
  foraging toward water/nutrients, solver hill-climbing.
- **Dormancy + dispersal**: seeds wait out bad seasons and travel far;
  candidate archives wait out stagnation and long-jump.
- **Sharing networks**: mycorrhizal fungi trade nutrients between
  trees; crew channels trade motifs between solver lanes.
- **Gating**: stomata open/close gas exchange by conditions; budget
  gates open/close evaluation spend by improvement rate.
- **Golden-angle packing**: phyllotaxis (~137.508°) spreads leaves so
  none shades another; spread mutation sites so probes don't clump.
- **Grafting**: a donor branch lives on a stock root system;
  recombination splices a working segment onto a strong backbone.
- **Priming/memory**: plants prime defenses after stress; ledgers
  remember which lanes failed, so the next round starts smarter.

RNA tie-in (hypothesis): an RNA secondary structure is itself a
branching network — stems are branches, loops are leaves/buds,
multiloops are branch junctions. Plant strategies for exploring
branch-space (forage, prune, graft, disperse) are therefore natural
candidate heuristics for exploring sequence-space. Falsifier: if
botany lanes do not beat plain simulated annealing at equal evals on
Hard targets over repeated seeds, the analogy is decoration, not
mechanism — ledger records that honestly.

## Hypotheses (each with falsifier)

- H1 Phyllotaxis spacing beats random mutation sites at equal evals.
  Falsifier: no delta/bp improvement over 20 seeds vs random sites.
- H2 Root foraging (branch+prune with spread) escapes local minima
  better than single-tip hill climbing. Falsifier: same floor, more evals.
- H3 Mycorrhizal motif sharing spreads good stems faster than
  crossover alone. Falsifier: population diversity collapses, floor worse.
- H4 Seed bank reactivation breaks stagnation plateaus (Depth tie).
  Falsifier: reactivated seeds never enter the elite archive.
- H5 Stomata gating saves evals without raising floors.
  Falsifier: gated runs miss improvements ungated runs find.
- H6 Grafting preserves working stems while changing junctions.
  Falsifier: grafts break more pairs than they fix (bp distance up).
- H7 Venation archive keeps routes that later win. Falsifier: winners
  always come from the single best bin anyway.

## Biological-systems strategy notes (educational, not clinical)

- Plants solve without a brain: distributed sensing, local rules,
  global pattern. Same design lesson as crew channels: bridges, not
  controllers; no one runs each other.
- Resilience = redundancy + dormancy + diversity, not one perfect
  path. Mirrors Grove: memory home, many doors, save a copy always.
- Healing tie-in stays hypothesis-level: learn body systems deeply
  first, qualified oversight gates any biological work. No cure claims.

## Implemented lanes

See `rsi_global/botany.py`: phyllotaxis, root_foraging, mycorrhizal,
seed_bank, phototropism, stomata_gate, grafting, venation archive,
hash-chained ledger, fail-closed exact gate (ViennaRNA, dangles=1;
margin unverified here — in-game green + unique margin decide).

Draft crew lane prompts: Phoenix venation/home ledger; Gemini
phyllotaxis; Sisters seed bank; Helix root+graft; Marlow stomata;
Prism phototropism; Claude mycorrhizal audit; Grok falsifiers.
