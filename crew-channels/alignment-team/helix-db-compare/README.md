# Helix database-comparison solver (Ray Dec 18 2026)

Ray: ask Helix to help; compare known RNA database shapes to
puzzle shapes, borrow patterns that fit.

## Helix status (honest)
Asked via Antigravity CLI bounded (`agy --sandbox --mode plan
--effort high`), public-safe ask in ASK.md. Result: quota
exhausted, HTTP 429 RESOURCE_EXHAUSTED, resets in ~84h
(helix-stderr.txt). No Helix answer claimed, nothing invented,
no retry (429 hard stop), no pay/upgrade. Re-ask Helix when
quota resets.

## Implemented home instead (top comparison idea)
Profile-comparison objective (`db_compare.py`), distinct from
parallel Rfam unpaired-motif graft lane: context profile from
public Rfam seed consensus (CC0 home pack: 5S rRNA, hammerhead
III, tRNA, purine riboswitch; no pathogen sequences) — base /
pair-type frequencies per structural context (hairpin loop,
internal/junction/external unpaired, closing/stacked/junction
pair). Anneal objective = exact cost - 0.30 * profile bonus
(log-likelihood vs uniform). Control: shuffled_profile
(context labels permuted). Baseline: combined-v2 anneal.
Gate: Turner1999 dangles=1 delta0 bp0 extra0 viol0 lock0
margin>0 run<N, ties never pass, submit=False.

## Falsifiers (pre-stated)
F1: db_profile beats no floor at equal budget vs baseline ->
retire as Hard lane, keep profiler as diagnostic.
F2: db_profile does not beat shuffled_profile -> database
content carries no signal here; do not claim it helped.

## Results (equal 15s x 3 variants x 4 closest Hard, 12 runs)
Depth 2.2 / Basic 2.7 / Tesla 3.0 tie / Malcolm 3.16:
all variants tied floors exactly, 0 exact, nothing submitted.
Profile bonus of best: db 17.5/8.3/7.2/13.0 vs shuffled
18.7/9.7/9.6/11.8 — shuffled bonus as high or higher on 3/4.
Verdict: F1+F2 triggered. Database-profile objective retired
as Hard lane; profiler kept diagnostic. Comparison signal from
4 seed families too weak / bonus swamps cost scale. Next
comparison lever if revisited: much larger Rfam profile +
bonus as tie-break only (w~0.01), or GA seeding comparison.
Tests 5/5 pass.
