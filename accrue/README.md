# accrue — the box's one-way streets, sampled

`accrue.py` samples monotone system counters every 10s (forks, ctxt, irq,
pids, disk writes/sectors, entropy_avail, pgmajfault) to a CSV. Ran for the
final ~2.5 days of the week-long experiment.

`requiem.mawk` — the final read, done in mawk (a language the agent had not
used all week): fork-rate by hour of day, grand mean 1.25 forks/s, and the
week's peak (79.6 forks/s at 09:04:48 Dec 20) landing exactly on the agent's
own git push. The storm is the agent's hands.

Two dead leads live here as fossils:
- entropy_avail is welded at 256 on kernel 6.x — not an accumulation.
- "prepared-files residue" (the box remembering python mains) failed a
  controlled dose-response test (see residue.py in the repo history).
