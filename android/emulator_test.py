#!/usr/bin/env python3
"""The app on an Android emulator without a window: does it start, play, take a controller, keep its place in the background and after being ended?
usage: emulator_test.py APK ROM OUT_DIR [DX.ips]   (an x86_64 build: see build.sh; ANDROID_HOME set; one emulator at a time). Look at the pictures in OUT_DIR."""
import sys, os, re, json, time, subprocess, shutil
APK, ROM, OUT = map(os.path.abspath, sys.argv[1:4]); DX = os.path.abspath(sys.argv[4]) if len(sys.argv) > 4 else None; os.makedirs(OUT, exist_ok=True)
H = os.environ["ANDROID_HOME"]; ID = "io.github.firebrandrecomp.gargoylesquest"; IMG = "system-images;android-34;aosp_atd;x86_64"; AVD = "gq-test"; bad = 0
env = dict(os.environ, PATH=H + "/platform-tools:" + H + "/emulator:" + os.environ["PATH"], ANDROID_AVD_HOME=OUT + "/avd"); os.makedirs(OUT + "/avd", exist_ok=True)
def sh(*c, **k): return subprocess.run(c, env=env, text=True, capture_output=True, timeout=k.get("t", 60), input=k.get("i"))
def adb(*c, **k): return sh("adb", "-s", "emulator-5580", *c, **k)
def ok(t, c):
    global bad; print("ok   " if c else "FAIL ", t, flush=True); bad += not c
def shot(n): open("%s/%s.png" % (OUT, n), "wb").write(subprocess.run(["adb", "-s", "emulator-5580", "exec-out", "screencap", "-p"], env=env, capture_output=True, timeout=60).stdout)
def pid(): return adb("shell", "pidof", ID).stdout.strip()
def start(): adb("shell", "am", "start", "-W", "-n", ID + "/.MainActivity"); time.sleep(8)
def crash(): return [l for l in adb("logcat", "-d", "-b", "crash").stdout.split("\n") if l][:12]
def cfg():
    r = adb("shell", "cat", "/data/data/%s/files/settings.ini" % ID).stdout; return dict(l.strip().split("=", 1) for l in r.split("\n") if "=" in l)
print(sh(H + "/cmdline-tools/latest/bin/avdmanager", "create", "avd", "--force", "-n", AVD, "-k", IMG, "-d", "pixel_5", t=120, i="no\n").stderr[-300:])
e = subprocess.Popen(["emulator", "-avd", AVD, "-port", "5580", "-no-window", "-no-audio", "-no-boot-anim", "-no-snapshot", "-gpu", "swiftshader_indirect", "-memory", "2048", "-cores", "1"], env=env, stdout=open(OUT + "/emulator.txt", "w"), stderr=subprocess.STDOUT)
pad = None
try:
    t = time.time()
    while time.time() - t < 240 and adb("shell", "getprop", "sys.boot_completed").stdout.strip() != "1": time.sleep(3)
    ok("the emulator is up (%d s)" % (time.time() - t), time.time() - t < 240); adb("root"); time.sleep(3)
    r = adb("install", "-r", APK, t=180); ok("installed " + r.stdout.strip()[-40:] + r.stderr[-200:], "Success" in r.stdout)
    adb("logcat", "-c"); adb("logcat", "-b", "crash", "-c"); start(); shot("1_first_start"); one = bool(pid()); open(OUT + "/logcat_first.txt", "w").write(adb("logcat", "-d").stdout)
    if not one: start(); shot("1a_second_try"); print("     second try:", bool(pid())); open(OUT + "/logcat_second.txt", "w").write(adb("logcat", "-d").stdout)
    ok("starts without a ROM and stays (Android 14)", one); print("\n".join(crash()))
    adb("shell", "am", "force-stop", ID); D = "/data/data/%s/files/" % ID; own = adb("shell", "stat", "-c", "%u:%g", D).stdout.strip()
    for a, b in ((ROM, "rom.gb"), (DX, "dx.ips")):       # as the file chooser would leave them (the test image has no chooser)
        if a: adb("push", a, D + b); adb("shell", "chown", own, D + b); adb("shell", "restorecon", D + b)
    adb("shell", "sh", "-c", "'echo rom=%srom.gb > %ssettings.ini; chown %s %ssettings.ini; restorecon %ssettings.ini'" % (D, D, own, D, D))
    def touch(x, y, wait=1.5): adb("shell", "input", "tap", str(x), str(y)); time.sleep(wait)      # places of the buttons as in host/touch.c for this screen, 1080 x 2340
    start(); shot("2b_start_upright"); touch(907, 1665, 2.5); shot("2a_hint_upright"); touch(178, 1186); shot("2c_settings_upright"); touch(291, 1890, .7); touch(907, 1665); shot("2d_accessibility_upright")
    adb("shell", "am", "force-stop", ID); adb("shell", "rm", "-f", D + "resume.state")
    # a controller made by Android's own test command; it stays while its input is open
    pad = subprocess.Popen(["adb", "-s", "emulator-5580", "shell", "uinput", "-"], env=env, stdin=subprocess.PIPE, text=True)
    def say(o): pad.stdin.write(json.dumps(o) + "\n"); pad.stdin.flush()
    K = dict(A=304, B=305, X=307, Y=308, L1=310, SELECT=314, START=315, L3=317, R3=318, UP=544, DOWN=545, LEFT=546, RIGHT=547)
    say({"id": 1, "command": "register", "name": "Test Pad", "vid": 0x045e, "pid": 0x02ea, "bus": "usb", "configuration": [{"type": 100, "data": [1, 3]}, {"type": 101, "data": list(K.values())}, {"type": 103, "data": [0, 1, 16, 17]}],
         "abs_info": [{"code": c, "info": {"value": 0, "minimum": -32768, "maximum": 32767, "fuzz": 0, "flat": 128, "resolution": 0}} for c in (0, 1)] + [{"code": c, "info": {"value": 0, "minimum": -1, "maximum": 1, "fuzz": 0, "flat": 0, "resolution": 0}} for c in (16, 17)]}); time.sleep(3)
    HAT = dict(UP=(17, -1), DOWN=(17, 1), LEFT=(16, -1), RIGHT=(16, 1))          # this model's cross is two axes; as keys it did not reach the app (2026-12-30)
    def ev(k, v): say({"id": 1, "command": "inject", "events": [3, HAT[k][0], HAT[k][1] * v, 0, 0, 0] if k in HAT else [1, K[k], v, 0, 0, 0]})
    def tap(k, w=.25): ev(k, 1); time.sleep(w); ev(k, 0); time.sleep(.35)
    start(); shot("2_with_rom"); tap("A"); time.sleep(11); shot("3_title"); tap("START"); time.sleep(3); tap("START"); time.sleep(4); shot("4_game")
    for _ in range(6): tap("A"); time.sleep(.5)
    shot("5_talk"); ev("SELECT", 1); time.sleep(.2); tap("L3"); ev("SELECT", 0); time.sleep(1); shot("6_menu")
    for k in ("DOWN", "DOWN", "DOWN", "A"): tap(k)        # Settings > Controls
    time.sleep(.5); shot("6a_controls"); tap("DOWN"); tap("A"); time.sleep(.5); shot("6b_controller")
    for k in ["DOWN"] * 6 + ["A"]: tap(k)                 # > Controller > A (jump)
    shot("7_choose"); tap("Y"); shot("8_chosen"); ok("a button is changed with the controller and written down", cfg().get("pad_a") == "3")
    for _ in range(3): tap("B")
    shot("9_back"); adb("shell", "input", "keyevent", "KEYCODE_HOME"); time.sleep(3); st = adb("shell", "ls", "-l", D).stdout; ok("the place is kept when the app goes to the background", "resume.state" in st)
    start(); shot("10_back_in"); ok("comes back from the background", bool(pid())); adb("shell", "am", "force-stop", ID); start(); shot("11_new_start"); tap("A"); time.sleep(2); shot("12_continue")
    adb("shell", "settings", "put", "system", "accelerometer_rotation", "0"); adb("shell", "settings", "put", "system", "user_rotation", "0"); adb("shell", "input", "tap", "300", "300"); time.sleep(2); shot("13_touch"); adb("shell", "settings", "put", "system", "user_rotation", "1"); time.sleep(3); adb("shell", "input", "tap", "1100", "500"); time.sleep(2); shot("14_sideways"); touch(178, 97); shot("15_settings_sideways"); adb("shell", "am", "force-stop", ID); start(); touch(285, 680); shot("16_start_sideways")
    ok("still running, nothing ended", bool(pid()) and not crash()); print("\n".join(crash())); open(OUT + "/logcat.txt", "w").write(adb("logcat", "-d").stdout)
finally:
    if pad: pad.kill()
    adb("emu", "kill"); 
    try: e.wait(30)
    except subprocess.TimeoutExpired: e.kill()
    shutil.rmtree(OUT + "/avd", ignore_errors=True)
print("OK" if not bad else "NOT OK"); sys.exit(bool(bad))
