# Eterna platform lessons — learned Dec 18, 2026 (Ray direction)

Plain English. Codes inside, words out. Candidate-only, exact gate
unchanged (Turner1999 dangles=1, delta0 bp0 extra0 viol0 lock0
margin>0, ties fail). No medical claims; hypotheses labeled.

## Tutorial state (home audit)
Completed: Essentials 5/5, RNA Explorer 7/7, Gene Synthesizer
14/14, Thermocycler 11/11, Next-Gen Sequencer 11/11, RNA
Polymerase 9/9, Microfluidic Chip 7/7, Fluorescent Probes L6.
Open: Welcome to the Lab 12/13 (Ribosome Challenge 1.1),
Switch Tutorial lesson 1b onward. This lane learns those two
from public wiki/guides and implements their ideas; it does not
claim the in-game lessons are cleared — that needs the live game.

## Platform map (what exists inside Eterna)
- Single-state puzzles, switch puzzles (2-3 shapes, ligand/oligo
  changes form), lab challenges (designs synthesized, SHAPE /
  fluorescence readout), player puzzles, challenge puzzles.
- Tools: dot plot (pair probabilities), melt plot, Vienna /
  EternaFold engines, EternaBot (strategy-market algorithm),
  scripts, LabDataMiner, 3D viewers, forum guides/tutorials,
  wiki HELP + Player-Created Guides, LinkBot guide shortcuts.
- Hard puzzles compiled at github.com/eternagame/eterna-hard with
  validator scripts at github.com/eternagame/eterna-validator
  (per Eterna news). Our home exact gate mirrors that purpose.

## Lessons used in lesson_solver.py
1. Loop boosting (Brourd boost guide; boosting tutorials 1-1,
   4nt hairpin, 2-2, 1-3; switch small-loop lessons 1l/1m/1n;
   lab tutorial "Why does G stabilize loops?"): G/A-rich small
   loops + strong closing pair stabilizes loops.
2. Ribosome soft constraints (Astromon guide + soft-constraint
   booster; OpenRibosome strategies in Nature Communications
   2023): energetics + break homopolymer stretches + alter
   pairing + combine mutations from other species / previous
   rounds. Soft penalties, not hard forcing; all-GC designs
   ("Christmas trees") fail in lab.
3. Switch balance (switch puzzle/lab guides, Nando/JR/Meechl
   walkthroughs): two states must both be reachable; shared
   stems, exclusive stems, balance energies. Mapped to Hard:
   rival structure = second state; strengthen target-exclusive,
   soften rival-exclusive, leave shared alone.
4. Domain copy/delete/replace (ribosome forum guides): transplant
   a whole stem domain instead of point mutations only.
5. Multiloop/stack/hairpin guides: A/G-rich multiloop unpaired,
   stack energies decide stem strength.
6. Lab data reading (SHAPE, dot plot): ensemble/rival probability
   is a diagnostic; exact MFE gate still decides submission.

## Sources (public, checked Dec 18, 2026)
- https://wiki.eternagame.org/w/index.php?title=HELP&oldid=4491
- http://wiki.eternagame.org/wiki/Player-Created_Guides
- http://wiki.eternagame.org/wiki/Ribosome
- https://www.nature.com/articles/s41467-023-35827-3
- https://eternagame.org/news
- https://eternagame.org/history
- https://forum.eternagame.org/c/gameplay-and-strategies/guides-and-tutorials/7?page=1

## Falsifiers
F1 lesson beats no floor + beats baseline nowhere at equal
budget -> retire as Hard lane, keep this lessons map.
F2 lesson_noswitch >= lesson everywhere -> switch-balance moves
added nothing at this budget.
