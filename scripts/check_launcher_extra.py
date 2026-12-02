"""Reads launcher.ini the way Launcher.cs does (Store.Load + Unescape + Split on a line break) and lists the extra lines."""
import os, sys
ini = os.path.join(os.environ["LOCALAPPDATA"], "foxhound", "launcher.ini")
def unescape(v):
    out, i = [], 0
    while i < len(v):
        if v[i] == "\\" and i + 1 < len(v):
            i += 1
            out.append("\n" if v[i] == "n" else v[i])
        else:
            out.append(v[i])
        i += 1
    return "".join(out)
for l in open(ini, encoding="utf-8").read().splitlines():
    if l.startswith("extra="):
        lines = unescape(l[6:]).split("\n")
        bad = [x for x in lines if not x.startswith("VICTORY_") or x.count("=") != 1]
        print(len(lines), "lines; malformed:", bad)
        if "-v" in sys.argv:
            print("\n".join(lines))
