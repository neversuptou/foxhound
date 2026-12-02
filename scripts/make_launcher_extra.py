"""Put the tuned play settings (PLAY.cmd) into the Foxhound launcher's `extra` field.
Usage: python make_launcher_extra.py [KEY=VAL ...]   (overrides / additions; KEY=  removes a key)
Writes %LOCALAPPDATA%\\foxhound\\launcher.ini (a backup launcher.ini.bak-orig is made once) and prints the lines.
The launcher keeps managing display / DLSS / frame generation / controls itself; those keys are not copied."""
import os, re, sys, shutil

GAME = r"C:\gta6\GTA6.Xbox.v1.0.2.1-CYBERLEEK"
INI = os.path.join(os.environ["LOCALAPPDATA"], "foxhound", "launcher.ini")
# Managed by the launcher rows, or only for the scripted benchmark.
SKIP = {"VICTORY_DLSS", "VICTORY_DLSS_MODE", "VICTORY_FRAMEGEN", "VICTORY_FRAMEGEN_FRAMES", "VICTORY_FRAMEGEN_X",
        "VICTORY_FRAMEGEN_ROOM_RESERVE", "VICTORY_FSR_FRAMEGEN", "VICTORY_FULLSCREEN", "VICTORY_DISPLAY",
        "VICTORY_MNK", "VICTORY_MNK_BINDINGS", "VICTORY_STREAMLINE_DIR", "VICTORY_KEYS", "VICTORY_MOUSE_CAPTURE",
        "VICTORY_IME_ENGLISH", "VICTORY_FRAME_INTERVAL_US", "VICTORY_TEXTURE_MAX", "VICTORY_CONTROLS_FILE", "VICTORY_LEAVE_OUT", "VICTORY_HELPER_PRIORITY"}

play = open(os.path.join(GAME, "PLAY.cmd"), encoding="utf-8", errors="replace").read().splitlines()
env = {}
for l in play:
    m = re.match(r"set (VICTORY_[A-Z0-9_]+)=(.*)$", l.strip())
    if m and m.group(1) not in SKIP:
        env[m.group(1)] = m.group(2)
for a in sys.argv[1:]:
    k, _, v = a.partition("=")
    k = k.upper() if k.upper().startswith("VICTORY_") else "VICTORY_" + k.upper()
    if v == "":
        env.pop(k, None)
    else:
        env[k] = v
# the launcher's own old extras that are not about texture size (TEXTURE_MAX=512 was cutting every texture to 512 px)
keep = {"VICTORY_WAIT_RESIDENT": "0", "VICTORY_FG_REFLEX_OFF": "1", "VICTORY_AMBIENT_SPECULAR_ALPHA": "0"}
for k, v in keep.items():
    env.setdefault(k, v)

lines = [f"{k}={v}" for k, v in sorted(env.items())]
text = open(INI, encoding="utf-8").read().splitlines()
if not os.path.exists(INI + ".bak-orig"):
    shutil.copy(INI, INI + ".bak-orig")
def esc(v):  # as the launcher reads a value: a doubled backslash is one, backslash-n is a line break
    return v.replace("\\", "\\\\")
extra = "extra=" + "\\n".join(esc(l) for l in lines)
out, done = [], False
for l in text:
    if l.startswith("extra="):
        out.append(extra)
        done = True
    else:
        out.append(l)
if not done:
    out.append(extra)
open(INI, "w", encoding="utf-8", newline="").write("\r\n".join(out) + "\r\n")
print("\n".join(lines))
print(f"\n{len(lines)} settings written to {INI}")
