"""python ab.py TAG exe  name:KEY=VAL,KEY=VAL ...  -> runs each hidden, appends one summary line per run to runs/TAG_summary.txt"""
import subprocess, sys
tag, exe = sys.argv[1], sys.argv[2]
for spec in sys.argv[3:]:
    name, _, kv = spec.partition(":")
    args = [a for a in kv.split(";") if a]
    this = next((a[1:] for a in args if a.startswith("@")), exe)
    args = [a for a in args if not a.startswith("@")]
    r = subprocess.run(["python3", "scripts/exp.py", f"{tag}_{name}", "--exe", this, *args, "--secs", "200"], capture_output=True, text=True)
    open(f"runs/{tag}_summary.txt", "a").write(f"{name} {r.stdout.splitlines()[0] if r.stdout else r.stderr[-200:]}\n")
