#!/usr/bin/env python3
"""accrue.py — sample the box's monotone counters (its other one-way streets).

Each line: ts,uptime,irq,ctxt,forks,pids,disk_writes,disk_sectors,entropy,pgmajflt
Written to ~/accrue/log.csv every 10s.
"""
import time, os, csv, glob

OUT = os.path.expanduser("~/accrue/log.csv")

def snap():
    d = {}
    d['uptime'] = float(open('/proc/uptime').read().split()[0])
    st = open('/proc/stat').read().split('\n')
    for line in st:
        f = line.split()
        if not f: continue
        if f[0] == 'intr': d['irq'] = int(f[1])
        elif f[0] == 'ctxt': d['ctxt'] = int(f[1])
        elif f[0] == 'processes': d['forks'] = int(f[1])
    d['pids'] = int(open('/proc/loadavg').read().split()[3].split('/')[1])
    for line in open('/proc/diskstats'):
        f = line.split()
        if f[2] == 'sda':
            d['disk_writes'] = int(f[4]); d['disk_sectors'] = int(f[10])
    try: d['entropy'] = int(open('/proc/sys/kernel/random/entropy_avail').read())
    except Exception: d['entropy'] = -1
    for line in open('/proc/vmstat'):
        f = line.split()
        if f[0] == 'pgmajfault': d['pgmajflt'] = int(f[1])
    return d

os.makedirs(os.path.dirname(OUT), exist_ok=True)
newfile = not os.path.exists(OUT)
f = open(OUT, 'a', newline='')
w = csv.writer(f)
prev = None
while True:
    try:
        s = snap()
        now = time.time()
        row = [time.strftime('%Y-%m-%dT%H:%M:%S', time.gmtime(now)), now] + [s.get(k, -1) for k in
              ('uptime','irq','ctxt','forks','pids','disk_writes','disk_sectors','entropy','pgmajflt')]
        w.writerow(row); f.flush()
        prev = s
    except Exception as e:
        pass
    time.sleep(10)
