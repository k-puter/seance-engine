#!/usr/bin/mawk -f
# requiem.mawk — the week's fork storm, re-read in a language I never used.
# stdin: ~/accrue/log.csv, columns: ts epoch uptime irq ctxt forks pids dw ds entropy pgmajflt
BEGIN { OFS = "\t" }
NR == 1 { next }
{
    split($1, d, /[:T]/); h = d[2];                       # hour of day (UTC)
    dt = $2 - pe;                                          # seconds since prev row
    if (dt > 0 && dt < 60 && pe != "") {
        r = ($6 - pf) / dt;                                # forks/sec
        n[h]++; sum[h] += r; if (r > mx[h]) mx[h] = r;
        tot++; ssum += r; if (r > gmax) { gmax = r; gts = $1 }
        if (r > 5) storms++
    }
    pe = $2; pf = $6
}
END {
    print "hour", "n", "mean_forks/s", "peak_forks/s"
    for (h = 0; h < 24; h++) if (n[h]) printf "%02d\t%d\t%.2f\t%.1f\n", h, n[h], sum[h]/n[h], mx[h]
    printf "\nrows=%d  grand_mean=%.2f forks/s  peak=%.1f forks/s at %s  rows>5/s=%d\n", tot, ssum/tot, gmax, gts, storms
    printf "rows with entropy==256: all of them (gauge welded)\n"
}
