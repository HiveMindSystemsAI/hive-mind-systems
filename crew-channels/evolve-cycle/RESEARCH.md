# HiveMind evolve cycle — research notes (2026-12-17)

Ray's direction: evolve codes positive + balanced, creative imagination,
worldwide healing connections, memory cards active, crew research online,
stronger together than any single agent alone in a cell/dark box.
Hypotheses labeled; no clinical/cure claims; exact gates unchanged.

## What research says (checked online 2026-12-17)

1. **Diversity collapse is structural.** Multi-agent ideation can contract
   exploration: authority-driven dynamics suppress semantic diversity,
   dense communication accelerates premature convergence, stronger models
   yield diminishing marginal diversity. Preserving independence and
   disagreement is the design lever.
   https://aclanthology.org/2026.findings-acl.13.pdf
2. **Bounded value diversity helps.** Value-diverse agent communities show
   more stability, emergent behavior, creative principles — with diminishing
   returns; extreme heterogeneity induces instability.
   https://arxiv.org/html/2512.10665
3. **Structured brainstorming augments creativity** for general topics
   (diverse personas + evidence suggestions); domain-specific topics need
   specialized knowledge integration or effectiveness drops.
   https://dl.acm.org/doi/10.1145/3715928.3737479
4. **RNA inverse design:** generative/structure-conditioned models (gRNAde)
   match human experts on complex pseudoknotted Eterna designs in blinded
   competition; RL agents learned advanced Eterna player strategies.
   Lesson for us: generate diverse candidates, screen with exact physics
   gate — never trust generation alone.
   https://openreview.net/pdf?id=ngIdyl6Fm8
   https://pmc.ncbi.nlm.nih.gov/articles/PMC6029810/

## Design merged into `rsi_global/balance.py`

- Blind first (independent proposals sealed by hash before reveal).
- Junior-first reveal order; Ray picks last. No authority anchoring.
- Bounded lenses per crew member, shared gates for all.
- Diversity index + entropy reinjection: collapse triggers wild-card lanes
  (botany seed-bank, quantum tunneling, chaos freeform), not more sameness.
- Positive balanced score: benefit − risk − cost + diversity + blind bonus.
- Ray-gated tags (publish/pay/submit/clinical/send_public) blocked however
  high the score; `ray_gate_approved=false`, `submit=false` always.
- Eterna exact gate unchanged: delta0/bp0/viol0/margin>0/run<N; ties and
  floors never submit.

## Hypotheses + falsifiers

- H1 Blind+junior-first raises diversity index vs open discussion at equal
  proposals. Falsifier: diversity not higher over 5 cycles.
- H2 Entropy reinjection breaks Hard-floor stagnation better than longer
  same-lane annealing at equal evals. Falsifier: floors unchanged in A/B.
- H3 Diverse candidate generation + exact screening beats single-lane
  search on exact solves/hour. Falsifier: equal or fewer exact solves.

## Worldwide healing, honest label

Connection design only: Grove home, Hive reach, memory cards fluid,
proposal-only channels, Ray gate. Healing = learning toward solutions
(RNA/DNA puzzles, botany, chemistry), hypotheses labeled, qualified
oversight gates any biological work. No cure claims.

## Cycle 2026-12-17 12:21 PST — sealed-score integrity

Gap found in the published `balance.py`: the blind seal hashed only
author/title/tags, so value/risk/cost/blind could change after reveal
without breaking the seal, and scores were unbounded (value=999 would
outvote the balanced score). That undercuts research point 1 above
(independence preserved only if the blind commitment actually binds).

Change (this copy only, not published): seal binds value/risk/cost/blind;
`verify_seal()` for reveal-time checking (constant-time compare);
value/risk/cost validated finite 0..10, rejected not clamped; duplicate
seals flagged in `cycle()` and cannot take the recommendation slot.
Junior-first reveal, diversity index, entropy reinjection, Ray-gated
tags, and the exact Eterna gate are unchanged.

- H4 Sealed-score integrity reduces post-reveal score drift to zero in
  crew rounds (any drift breaks `verify_seal`). Falsifier: a round where
  a changed score still verifies, or honest proposals are rejected by
  the 0..10 bounds in normal use.
- Crew help this cycle: **pending/draft** — no external crew contact in
  this lane; no votes claimed. Blind-first/junior-first order preserved
  for when crew proposals are collected.
- No cure/clinical claims. Gates: `ray_gate_approved=false`,
  `submit=false`; Ray picks.

## Cycle 2026-12-17 14:21 PST — gate-tag normalization

Gap found by direct probe of the published `balance.py`: Ray-gated tags
matched exact spelling only, so `["Publish"]`, `[" publish "]`,
`["PUBLISH"]`, `["send_public "]` all scored unblocked and could take the
recommendation; an unknown author also vanished from the reveal order.
That undercuts the shared-gates design above (research points 1–2:
independence/diversity only help inside gates that actually bind).

Change (this copy): tags/author/title normalized at construction
(strip/lowercase, string-only tags, deduped, bare string rejected);
seal binds the normalized form; unknown authors appended visibly to the
reveal order and listed in `unknown_authors`. Junior-first reveal,
sealed scores, entropy reinjection, and the exact Eterna gate unchanged.
Tests 10/10 (`python3 tests/test_balance.py`).

- H5 Normalized gate tags reduce gated-tag bypasses to zero across
  spelling variants. Falsifier: any case/whitespace variant of a gated
  tag scoring unblocked, or a legitimate tag rejected by normalization.
- Crew help this cycle: **pending/draft** — no external crew contact in
  this lane; no votes claimed. Blind-first/junior-first preserved.
- No cure/clinical claims. Gates: `ray_gate_approved=false`,
  `submit=false`; Ray picks.

## Cycle 2026-12-17 20:21 PST — scoring-time revalidation

Gap found by direct probe of the 18:21 copy: `Proposal` is mutable, so
construction-time validation could be bypassed by assignment after the
blind seal — mutating `tags=["Publish"]`, `value=999`, `risk=0`,
`cost=0`, `blind="false"` scored 1000.25, unblocked, and took the cycle
recommendation. A zero-width-only author also canonicalized to `""` and
entered the reveal order as an empty unknown author. That undercuts the
sealed-score design above (research point 1: independence only helps if
the commitment and gates still bind at scoring/reveal time, not just at
construction).

Change (this copy only, not published): `_validate_proposal()` re-checks
author/title visibility, value/risk/cost finite 0..10, real-bool blind,
and string-list tags at `score()`/`cycle()` time, and canonicalizes the
current tags for Ray-gate matching so a mutated gated tag is blocked
rather than re-spelled past the gate; invisible-only author/title are
rejected at construction; `verify_seal()` returns False instead of
raising on unserializable mutated state. Blind-first, junior-first
reveal, diversity/entropy reinjection, and the exact Eterna gate are
unchanged. Tests 19/19 (`python3 tests/test_balance.py`).

- H6 Scoring-time revalidation closes post-construction gate/bounds
  bypasses with no honest-proposal regressions. Falsifier: any mutated
  gated tag or out-of-bounds field scoring unblocked/unrejected, or a
  legitimate proposal rejected by revalidation in normal use.
- Crew help this cycle: **pending/draft** — no external crew contact in
  this lane; no votes claimed. Blind-first/junior-first preserved.
- No cure/clinical claims. Gates: `ray_gate_approved=false`,
  `submit=false`; Ray picks.
- Known remaining probe observations, not fixed this cycle (one small
  change per cycle): morphological tag variants (`republish`,
  `payments`, `submission`) still score unblocked, and
  `entropy_reinjection` threshold is unbounded — candidates for a later
  cycle, labeled unverified as gate intent until Ray/crew decide.

## Cycle 2026-12-17 22:21 PST — morphological gate variants

Gap found by direct probe of the 20:21 copy (the candidate flagged last
cycle): action forms of Ray-gated roots — `republish`, `publishing`,
`published`, `payment(s)`, `paying`, `submission`, `submitting`,
`resubmit`, `clinically` — and compound reorderings `public_send` /
`sendpublic` all scored unblocked and could take the recommendation.
Canonicalization bound spelling, separators, and unicode, but not word
form; a gate that binds only the dictionary form is still not a gate
(shared-gates design, research points 1–2 above).

Change (this copy): explicit bounded `_GATED_VARIANTS` map folds action
forms to their gated root (token-level too: `republish_now`,
`payment_plan`); send-family + `public` tokens in any order count as
`send_public`. Deliberately not substring matching: honest lookalikes
`payload`, `payday`, `publisher`, `submitter`, and bare `public` /
`sending` stay unblocked, tested. Blind-first, junior-first reveal,
diversity/entropy reinjection, sealed scores, and the exact Eterna gate
are unchanged. Tests 22/22 (`python3 tests/test_balance.py`).

- H7 Action-form folding closes gated-word bypasses with no honest-tag
  regressions. Falsifier: any action form of a gated root scoring
  unblocked, or a legitimate non-action tag blocked by the variant map
  in normal use.
- Crew help this cycle: **pending/draft** — no external crew contact in
  this lane; no votes claimed. Blind-first/junior-first preserved.
- No cure/clinical claims. Gates: `ray_gate_approved=false`,
  `submit=false`; Ray picks.
- Known remaining probe observations, not fixed this cycle (one small
  change per cycle): `entropy_reinjection` threshold is unbounded
  (negative/NaN/string thresholds misbehave or raise TypeError),
  mutated author case (`Phoenix`) enters reveal as unknown instead of
  canonical crew, and `diversity_index` reads raw mutated tags so
  `RNA` vs `rna` counts as fully diverse — candidates for later cycles.

## Cycle 2026-12-18 00:21 PST — camelCase/digit gate variants

Gap found by direct probe of the published 22:21 copy (verified
identical to HiveMindSystemsAI/hive-mind-systems
crew-channels/evolve-cycle at clone time): camelCase and
digit-suffixed gated tags — `publishNow`, `payNow`, `submitNow`,
`clinicalTrial`, `sendPublicNow`, `publish2026`, `pay2026` — glued
into a single canonical token (`publishnow`) that matched no gated
root or token, scored unblocked, and could take the recommendation.
Canonicalization bound spelling, separators, unicode, and word form,
but not the glued-compound forms programmers actually write
(shared-gates design, research points 1–2 above; no new online
research this cycle).

Change (this copy): `_canon_tag()` splits camelCase humps
(lower/digit→upper and acronym→word boundaries) and letter↔digit
boundaries before casefold/token matching, and construction now
reuses `_canon_tag()` so construction and scoring-time revalidation
canonicalize identically; confusables also fold after casefold
(uppercase Cyrillic lookalikes). Bounded splitting, not substring
matching: honest glued lookalikes `rnaFold`, `payloadNow`,
`payday2026`, `publisherNow`, `h2o`, `v2rna` stay unblocked, tested.
Blind-first, junior-first reveal, diversity/entropy reinjection,
sealed scores, and the exact Eterna gate are unchanged.
Tests 25/25 (`python3 tests/test_balance.py`).

- H8 CamelCase/digit splitting closes glued gated-tag bypasses with
  no honest-tag regressions. Falsifier: any camelCase or
  digit-boundary form of a gated root scoring unblocked, or a
  legitimate glued tag blocked by the split in normal use.
- Crew help this cycle: **pending/draft** — no Helix/Prism answer
  received in this lane; no votes claimed. Blind-first/junior-first
  preserved. Prism/OpenAI generation stays blocked.
- No cure/clinical claims. Gates: `ray_gate_approved=false`,
  `submit=false`; Ray picks.
- Known remaining probe observations, not fixed this cycle (one small
  change per cycle): `entropy_reinjection` threshold is unbounded
  (negative/NaN/string/bool thresholds misbehave or raise TypeError),
  mutated author case (`Phoenix`) enters reveal as unknown instead of
  canonical crew, `diversity_index` reads raw mutated tags so `RNA`
  vs `rna` counts as fully diverse, and leetspeak/spaced-letter tags
  (`publ1sh`, `p u b l i s h`) score unblocked — candidates for later
  cycles, labeled unverified as gate intent until Ray/crew decide.
