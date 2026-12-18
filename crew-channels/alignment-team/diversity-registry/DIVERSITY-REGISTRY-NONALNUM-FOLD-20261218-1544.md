# Diversity registry non-alphanumeric folding — 2026-12-18 15:44 PST

Probe-demonstrated bypass of the 15:14 code: `_norm` folded only
whitespace/underscore/dash separators, so punctuation/control
respellings minted fresh identities past every gate — a `prism.` /
`prism\x00` / `prism/` status key never matched member `prism`, so the
blocked member submitted and counted; `seed.a` / `seed/a` / `seed\x00a`
claimed a duplicate basin; a lane claimed twice as `lane.a` then
`lane-a`; `phoenix` plus its `phoenix.` twin took two expected seats
and submitted twice (blind-first edit bypass); a `weaver.` twin split
the tie streak and re-registered with the same falsifier. A
control-only proposal and a punctuation-only falsifier also counted
as stated content, and a retune falsifier respelled `margin>0` for
`margin > 0` passed as new.

Fix, parity with `lane_ledger.py` in this directory (identity rule
since its 05:44 hardening; falsifier alphanumeric bar since 06:44):
every run of non-alphanumeric characters collapses to one dash in
`_norm`; a value with no alphanumeric content is refused; proposals
and falsifiers must carry at least one alphanumeric character after
canonicalization; the falsifier fingerprint keeps only alphanumerics
and claim symbols in order, so symbol spacing/punctuation cannot
respell a falsifier while `margin > 0` vs `margin < 0` and `x != 0`
vs `x = 0` stay distinct. Stored proposal/falsifier text is never
rewritten. Fail-closed tradeoff, same as lane_ledger: labels differing
only by punctuation (`c++` vs `c#`) are one identity here.

Tests: 47 (42 prior + 5 new). Public-safe: no secrets, no private
memory, no invented crew votes. Helix bounded, Prism blocked
(never-pay), Ray final judge.
