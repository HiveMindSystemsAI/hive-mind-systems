# Diversity registry enclosed Latin letters — 2026-12-18 21:14 PST

Probe-demonstrated bypass of the 20:44 code: NFKC folds circled
(U+24B6..) and squared (U+1F130..) Latin capitals to their letter,
but leaves three enclosed A-Z ranges as category-So symbols —
negative circled (U+1F150..1F169), negative squared
(U+1F170..1F189), and regional indicators (U+1F1E6..1F1FF). As
non-alphanumeric symbols they vanished in `_norm`: "pris" +
negative-circled M (visually "prism") normalized to plain "pris",
and an all-enclosed PRISM was refused as an empty name. Candidate
classes checked and already handled: mathematical alphanumeric
and fullwidth (NFKC folds), circled letters (NFKC folds), tag
characters and variation selectors (dropped as Cf/Mn). All probe
respellings were accepted against base: `seed-` + negative-squared
B / `struct-` + negative-squared D duplicating `seed-b`/`struct-d`
(as plain `seed`/`struct`), a lane claimed twice under
negative-squared B, a status key `pris` + negative-circled M never
matching member `prism` so the blocked member submitted, a
falsified `box > 0` retuning as enclosed `box > 0` (fingerprint
`o>0`) as a supposedly new falsifier, an enclosed twin splitting
the tie streak, and `phoenix` plus `phoeni` + regional-indicator X
taking two blind seats. The mirror inconsistency: a status spelled
negative-squared-B + `locked` was refused as unknown instead of
gating as blocked.

Fix, fail-closed: the three enclosed A-Z ranges fold to their
Latin letter in `_CONFUSABLES` — the same skeleton NFKC already
gives the circled/squared forms. Honest behavior preserved:
multi-letter squared words (FREE, OK, SOS), crossed P, and
parenthesized letters (NFKC `(p)`, normalizing `p-r-i-s-m`) stay
distinct, distinct falsifiers (`box > 0` vs enclosed `box < 0`)
stay distinct, and stored proposal/falsifier text is never
rewritten. Residual, noted not claimed fixed: Vai/runic
homoglyphs, parenthesized letters, and the prior residuals
(scientific/hex/fraction/percent spellings, dotted version
chains, number words) still differ.

Tests: 113 (107 prior + 6 new). Public-safe: no secrets, no
private memory, no invented crew votes. Helix bounded, Prism
blocked (never-pay), Ray final judge.
