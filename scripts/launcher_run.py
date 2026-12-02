"""Runs the game through the launcher (Foxhound.exe --play) with the scripted keys of the benchmark, N seconds, kills it, parses the launcher's log.
python launcher_run.py NAME [secs]   (needs make_launcher_extra.py to have written launcher.ini with VICTORY_KEYS=... for the walk)"""
import os, subprocess, sys, time, glob, re
GAME = r"C:\gta6\GTA6.Xbox.v1.0.2.1-CYBERLEEK"
LOGS = os.path.join(os.environ["LOCALAPPDATA"], "foxhound", "logs")
name = sys.argv[1]; secs = int(sys.argv[2]) if len(sys.argv) > 2 else 230
def kill():
    for n in ("Foxhound.exe", "victory.exe", "game_scarlett_master.exe"):
        subprocess.run(["taskkill", "/F", "/IM", n], capture_output=True)
kill(); time.sleep(3)
before = set(glob.glob(os.path.join(LOGS, "foxhound-*.log")))
subprocess.Popen([os.path.join(GAME, "Foxhound.exe"), "--play"], cwd=GAME)
time.sleep(secs); kill(); time.sleep(3)
new = sorted(set(glob.glob(os.path.join(LOGS, "foxhound-*.log"))) - before)
if not new: print("no new launcher log"); sys.exit(1)
dst = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "runs", name + ".log")
open(dst, "wb").write(open(new[-1], "rb").read())
print(subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "exp.py"), "--parse", dst], capture_output=True, text=True).stdout)
