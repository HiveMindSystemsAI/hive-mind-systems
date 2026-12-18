# Lane ledger surrogate hardening — evolve 2026-12-18 07:44 PST

One improvement, probe-demonstrated before the fix, fail-closed after.

## Probe (other fields first)

Checked the fields the 07:14 control/bidi fix did not touch:
identity fields (lane/hypothesis/basin) already canonicalize
control/bidi/tag payloads away in `_norm()`; type confusion in
cycle/evals (float/str/bool/None), outcome (case/bytes/None/list),
basin (int/list/bytes), retire_after, and checkpoint counts all
already fail closed. No bypass there.

## Gap

The falsifier is stored as written, and `_check_falsifier()` did not
refuse unpaired surrogates (U+D800–U+DFFF, category Cs). A falsifier
carrying a lone surrogate was accepted and hash-chained —
`_entry_hash()` uses `json.dumps` with `ensure_ascii`, which escapes
surrogates instead of failing, so `verify_chain()` still passed —
but the stored entry then crashed every UTF-8 export or report that
printed it (`UnicodeEncodeError: surrogates not allowed`): a
poisoned record that could neither be shown nor shipped, sitting
inside a chain that claims to verify. Probe: lone high, lone low,
and pair-as-two-code-units surrogates all accepted before the fix,
UTF-8 export of the entry crashed.

## Fix

`_check_falsifier()` now refuses category Cs outright, alongside the
07:14 control/line-separator/bidi/tag refusal. No honest text is
lost: valid Unicode text never contains unpaired surrogates — emoji
and other astral characters are single code points in Python 3 and
stay accepted verbatim, as do RTL scripts without bidi controls and
combining accents. Identity fields were already safe (`_norm()` maps
surrogates to dashes; a surrogate-only name is refused) and are now
pinned by test.

Residual, noted not claimed: falsifier/identity length is unbounded
(1 MB accepted in probe) — a cap is a design call for a later cycle,
not silently imposed here.

## Tests

38 total, all passing (35 prior + 3 new in
`TestSurrogateHardening0744`): 4 surrogate variants refused with
nothing recorded; honest emoji/Hebrew/combining-accent falsifiers
accepted verbatim and UTF-8-exportable; surrogate identity folds
clean; chain verifies.

## Gates

Public-safe own code, stdlib only. No secrets, no private memory, no
invented crew answers (crew pending/draft, Prism blocked, Helix no
answer this lane), never pay, Ray final judge. Nothing submitted to
Eterna by this lane; `ray_gate`/`submit` stay False in summaries.
