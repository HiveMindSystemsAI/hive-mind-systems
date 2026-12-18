# Eterna platform lessons solver — Dec 18, 2026

Ray direction: learn everything inside the Eterna platform and
use the ideas. See LESSONS.md for the platform map, tutorial
state (Ribosome 1.1 + Switch 1b onward were the open lessons),
and sources.

Implemented moves: loop boosting (G/A small loops, closing-pair
GC, multiloop A/G), ribosome soft constraints (homopolymer +
GC-extreme soft penalty, domain copy/replace transplant), and
switch balance (strengthen target-exclusive pairs, soften
rival-exclusive pairs, shared pairs untouched).

Gate: Turner1999 dangles=1 exact, delta0 bp0 extra0 viol0 lock0
margin>0, ties fail, candidate-only submit=False. Floors are
costs, lower better.

Experiment: equal 12s x baseline/lesson/lesson_noswitch x 4
closest Hard (Depth 2.2, Basic 2.7, Tesla 3.0 tie, Malcolm
3.16). All 12 runs tied floors exactly, 0 beats, 0 unique
exact, nothing submitted. Falsifiers F1+F2 triggered at this
budget: lesson lane retired as a Hard lane; LESSONS.md platform
map + move machinery kept as infrastructure. Note lesson eval
counts were lower (subopt rival calls cost time) — equal time,
not equal evals, stated honestly.

Tests 5/5 pass, secret scan clean.
