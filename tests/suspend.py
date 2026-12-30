#!/usr/bin/env python3
"""Sleep and wake, as the Steam Deck does to a running game: plays 16 s, and again with 12 s asleep (SIGSTOP) in the middle.
The game must have gone on by the same time in both: no rush to catch up, no standstill.  usage: suspend.py PROGRAM ROM"""
import sys, os, subprocess, tempfile, time, signal, shutil
prog, rom = map(os.path.abspath, sys.argv[1:3]); env = dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy"); C = 4194304
def cycles(d):
    s = "RUN 1\nLOAD %s/resume.state\nMARK\n" % d
    r = subprocess.run([prog, "--script", "-", "--rom", rom, "--data-dir", d], input=s, text=True, capture_output=True); return [l for l in r.stdout.split("\n") if len(l.split()) == 4][-1].split()
def play(awake, nap, more):
    d = tempfile.mkdtemp(); p = subprocess.Popen([prog, "--rom", rom, "--data-dir", d, "--ui", "ok"], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    time.sleep(awake)
    if nap: p.send_signal(signal.SIGSTOP); time.sleep(nap); p.send_signal(signal.SIGCONT)
    time.sleep(more); p.send_signal(signal.SIGTERM); p.wait(10); c = cycles(d); shutil.rmtree(d); return int(c[2]) / C
a, b, c = play(8, 0, 8), play(8, 12, 8), play(8, 0, 0)
print("game time: 16 s awake %.2f s | 8 s, 12 s asleep, 8 s: %.2f s | only the first 8 s: %.2f s" % (a, b, c))
ok = abs(a - b) < .6 and b - c > 6 and abs(a - 16) < 1.5; print("ok" if ok else "FAIL"); sys.exit(not ok)
