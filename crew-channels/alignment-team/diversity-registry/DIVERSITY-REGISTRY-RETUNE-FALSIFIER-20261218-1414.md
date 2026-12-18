# diversity_registry retune-falsifier gate — 2026-12-18 14:14 PST evolve

Probe-demonstrated gap between the documented gate and the code: the
module docstring and README both say retuning a retired hypothesis
"must state a new falsifier", but `register()` never compared the new
falsifier against any prior version's. Retirement was a revolving
door:

- Falsified hypothesis re-registered with the **identical** falsifier
  and came back active as version 2; same after retired-ties.
- A cosmetic respelling (case, extra whitespace, zero-width char,
  trailing period) also re-registered.
- Cycling back worked too: v1 falsifier A falsified, v2 falsifier B
  falsified, v3 falsifier A active again — an already-falsified claim
  returning unchanged.

Fix (fail-closed, no API change — returned item dict keeps its shape):
the registry keeps an internal per-hypothesis history of falsifier
fingerprints for every version ever registered, and `register()`
refuses a falsifier whose fingerprint matches any prior version's.
The fingerprint canonicalizes like identities do (NFKC + casefold,
invisible format chars removed), treats hyphen/underscore/whitespace
spelling as one, and ignores trailing sentence punctuation — while
keeping symbols, so "margin > 0" and "margin < 0" remain distinct
claims. A genuinely new falsifier still retunes as the next version,
and a different hypothesis may use a falsifier another one used.

Tests: 30 total (4 new), all passing. Secret/private-data scan clean.
Public-safe: no secrets, no private memory, no invented crew answers.
Roster honest: Helix bounded, Prism blocked never-pay, Lisa family
shorthand, others pending — no crew votes claimed. Gates stand:
never pay, Ray final judge. Nothing submitted to Eterna by this lane.
