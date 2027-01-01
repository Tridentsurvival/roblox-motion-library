"""Makes the previews that are missing or older than their move file. --only-check says which ones."""
import hashlib, json, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; LIST = ROOT/"previews/made_from.json"


def mark(f): return hashlib.sha256(f.read_text(encoding="utf-8").replace("\r\n", "\n").encode()).hexdigest()[:16]


def main():
    LIST.parent.mkdir(exist_ok=True); made = json.loads(LIST.read_text()) if LIST.exists() else {}
    files = {f.stem: f for f in sorted((ROOT/"moves").glob("*.json"))}
    for n, f in files.items():
        if made.get(n) == mark(f) and (LIST.parent/f"{n}.gif").exists(): continue
        print("needs a preview:", n, flush=True)
        if "--only-check" in sys.argv: continue
        subprocess.run([sys.executable, "-W", "ignore", ROOT/"tools/preview.py", f, "--out", LIST.parent], check=True, timeout=900)
        made[n] = mark(f); LIST.write_text(json.dumps(made, indent=1)+"\n")  # saved as we go, so a stop loses nothing
    for old in LIST.parent.glob("*.[gp][in][fg]"):
        if old.stem not in files: old.unlink()
    if "--only-check" not in sys.argv: LIST.write_text(json.dumps({n: made[n] for n in files}, indent=1)+"\n")


if __name__ == "__main__":
    main()
