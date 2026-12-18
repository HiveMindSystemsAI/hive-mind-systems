# lane_ledger resource-bound hardening — 2026-12-18 10:44 PST evolve

Probe-demonstrated bypass of the 10:14 code (exact-type hardening,
commit 5934b4d). No field had a size bound:

- A 2 MB falsifier was accepted and hash-chained. Because
  `verify_chain()` revalidates + rehashes every entry on every
  `record()` / `retire_due()` / `summary()` call, 20 verifications of
  that one entry took ~50 s — one oversized record taxed every later
  decision. A rehashed oversized stored entry verified `True`.
- A 1 MB lane name, and a ligature string expanding 3x under NFKC
  normalization, were likewise accepted.
- Counts were unbounded: `cycle=2**70` was accepted and then locked
  the ledger forever (every real cycle is "backdated" against it),
  and `cycle`/`evals=10**5000` crashed `record()` with Python's raw
  int-to-string digit-limit error instead of a clean refusal.

Fix (fail-closed, checked before any normalization/hashing, and
re-checked in the stored-entry schema so a rehashed oversized entry
is tampering):

- Identity fields (lane/hypothesis/basin parts): raw input ≤ 1024
  chars, canonical form ≤ 256 chars.
- Falsifier: ≤ 4096 chars (one stated claim, one line).
- Every count (cycle, evals, seq, retire config, checkpoint):
  ≤ 2^53−1, the largest integer JSON consumers represent exactly —
  beyond it distinct cycles collapse in other languages' parsers.
- `summary()` no longer carries oversized tampered hypothesis keys
  into reports.

Honest names, claims, and cycle numbers are nowhere near these
bounds; boundary sizes (256-char identity, 4096-char falsifier,
2^53−1 counts, in-bounds NFKC expansion) still record and verify.

Tests: 66 total (6 new in `TestResourceBoundHardening1044`), all
passing. Public-safe: no secrets, no private memory, no invented
crew answers. Roster unchanged: Phoenix/Helix yes bounded;
Gemini/Sisters/Marlow pending; Prism blocked (never-pay);
Claude/Grok support. Gates stand: `ray_gate`/`submit` stay False.
