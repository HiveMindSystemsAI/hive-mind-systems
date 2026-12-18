# diversity_registry Unicode canonicalization hardening — 2026-12-18 13:44 PST evolve

Probe-demonstrated fail-open in identity normalization (`_norm` was
ASCII-minded: `lower()` + `[\s_-]` separators). Spellings that render
the same were different identities, bypassing every gate keyed on it:

- A fullwidth status key (`ｐｒｉｓｍ: blocked`) never matched member
  `prism`, so the blocked member could submit and be counted as an
  answer — the 13:14 status gate defeated by key spelling.
- Zero-width (`seed\u200b-a`), non-breaking-hyphen (`seed\u2011a`), and
  fullwidth (`ｓｅｅｄ-a`) seed spellings claimed a duplicate basin;
  a zero-width lane label (`anti\u200b-tie`) claimed a second basin.
- Invisible-only text counted as content: proposal `\u200b\ufeff`
  submitted and revealed as an answer; invisible-only falsifier and
  hypothesis name registered.

Fix (fail-closed, no change for well-formed ASCII input): identities
canonicalize via NFKC + `casefold()` with Unicode format characters
(category Cf: zero-width space/joiner, BOM, soft hyphen, word joiner)
removed, and Unicode dash/minus variants treated as separators.
Proposals and falsifiers must contain visible (non-whitespace,
non-format) characters; stored text is otherwise the caller's.
Names differing only by a format character are one identity.
One prior test expectation updated: `pend\xading` (soft hyphen) was
refused at construction, now canonicalizes to `pending` and gates
submission — fail-closed either way, now consistent.

Tests: 26 total (6 new in `TestUnicodeCanonicalization1344`), all
passing. Secret/private-data scan clean. Public-safe: no secrets,
no private memory, no invented crew answers. Roster honest: Helix
bounded, Prism blocked never-pay, Lisa family shorthand, others
pending — no crew votes claimed. Gates stand: never pay, Ray final
judge. Nothing submitted to Eterna by this lane.
