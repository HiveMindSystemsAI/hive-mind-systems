# HiveMind evolve cycle — positive, balanced, creative

Ray's direction 2026-12-17: update codes consistently, stay positive and
balanced, creative imagination into active solutions, worldwide healing
connections, memory cards active, crew research online, stronger together
than any single agent alone.

- `rsi_global/balance.py` — blind-first proposals, junior-first reveal,
  diversity index, entropy reinjection wild-card lanes, positive balanced
  scoring, Ray-gated tags blocked, exact Eterna gate unchanged.
- `RESEARCH.md` — online research checked 2026-12-17 with sources,
  hypotheses + falsifiers. No clinical/cure claims.
- `memory-cards/EVOLVE-UPDATE.md` — public-safe card update for all crew.
- `run.py` / `out/cycle.json` — one cycle run, ledger valid.

Gates: `ray_gate_approved=false`, `submit=false`. Recommendation only;
Ray picks. Family votes each replication/advancement step.

## Cycle 2026-12-17 12:21 PST (this copy)

Sealed-score integrity: blind seal binds value/risk/cost/blind,
`verify_seal()`, bounded 0..10 scores, duplicate-seal flagging.
Tests: `python3 tests/test_balance.py` (stdlib runner, pytest-compatible).
Crew help: pending/draft, no votes claimed. Not published — parent/Ray decide.

## Cycle 2026-12-17 14:21 PST (this update)

Gate-tag normalization: probe found Ray-gated tags matched exact spelling
only (`Publish` / ` publish ` scored unblocked); tags/author/title now
normalize at construction, seal binds the normalized form, unknown
authors stay visible in reveal order. Tests 10/10. Crew help
pending/draft, no votes claimed. `ray_gate_approved=false`, `submit=false`.

## Cycle 2026-12-17 16:21 PST (this update)

Gate canonicalization: probe found separator variants (`send-public`,
`publish!`, `clinical_trial`) scored unblocked, `blind="false"` (string)
scored as blind, and `exact_gate` passed with a run but no limit. Tags now
canonicalize separators and token-match the Ray-gated set, `blind` must be
a real bool, and `exact_gate` fails closed on partial/non-finite inputs.
Tests 13/13. Crew help pending/draft, no votes claimed.
`ray_gate_approved=false`, `submit=false`.

## Cycle 2026-12-17 18:21 PST (this update)

Unicode gate canonicalization: probe found fullwidth / zero-width /
accented / Cyrillic-lookalike spellings of "publish" scored unblocked,
`exact_gate` passed negative run/n, and `score()` accepted unbounded
diversity. Tags/author now NFKC + format-char strip + accent strip +
confusable fold; `exact_gate`/`score()` fail closed on range. Tests
16/16. Crew help pending/draft, no votes claimed.
`ray_gate_approved=false`, `submit=false`.

## Cycle 2026-12-17 20:21 PST (this update)

Scoring-time revalidation: probe mutated a proposal after construction
(`tags=["Publish"]`, `value=999`, `blind="false"`) and it scored 1000.25
unblocked and took the recommendation; a zero-width-only author also
canonicalized to `""` in the reveal. `score()`/`cycle()` now revalidate
current state and canonicalize current tags for the Ray gate, invisible
author/title are rejected, and `verify_seal()` returns False (not raise)
on unserializable mutation. Tests 19/19. Crew help pending/draft, no
votes claimed. `ray_gate_approved=false`, `submit=false`. Not published —
parent/Ray decide.

## Cycle 2026-12-17 22:21 PST (this update)

Morphological gate variants: probe found action forms of Ray-gated words
(`republish`, `publishing`, `payment`, `submission`, `resubmit`,
`clinically`) and compound reorderings (`public_send`, `sendpublic`)
scored unblocked. An explicit bounded variant map folds action forms to
their gated root and send+public in any token order counts as
`send_public`; honest lookalikes (`payload`, `payday`, bare
`public`/`sending`) stay unblocked. Tests 22/22. Crew help
pending/draft, no votes claimed. `ray_gate_approved=false`,
`submit=false`.

## Cycle 2026-12-18 00:21 PST (this update)

CamelCase/digit gate variants: probe found glued gated tags
(`publishNow`, `payNow`, `submitNow`, `clinicalTrial`, `sendPublicNow`,
`publish2026`, `pay2026`) canonicalized to one token and scored
unblocked. Tag canonicalization now splits camelCase humps and
letter/digit boundaries before token matching (also at scoring time
for mutated tags); honest glued lookalikes (`rnaFold`, `payloadNow`,
`payday2026`, `h2o`) stay unblocked. Tests 25/25. Crew help
pending/draft, no votes claimed. `ray_gate_approved=false`,
`submit=false`.

## Cycle 2026-12-18 02:10 PST (this update)

Entropy threshold fail-closed: probe found
`entropy_reinjection(threshold=nan or >1)` reinjected wild-card lanes
even at diversity 1.0, `threshold<0` never reinjected even at
diversity 0.0, `True` was accepted as 1, and a string threshold
crashed with TypeError. Threshold now must be a finite number in
0..1 (ValueError otherwise), matching `score()` diversity validation.
Default 0.35 and cycle behavior unchanged. Tests 28/28. Crew help
pending/draft, no votes claimed. `ray_gate_approved=false`,
`submit=false`.
