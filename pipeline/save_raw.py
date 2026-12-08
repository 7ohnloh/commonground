"""Save new raw data to the team's private data repo in one step (owner: Dae).

pipeline/raw/ is a clone of the private repo heyitsdae/commongrounddata (see
README.md, "Raw data (team only)"). After running the scrapers, filter_basic.py
or classify.py, run from the repo root:

    python3 pipeline/save_raw.py --check                    # show what would be saved, save nothing
    python3 pipeline/save_raw.py -m "Re-scraped Google for kadm"

It commits everything new or changed in pipeline/raw/, pulls teammates'
updates, then pushes. It stops without pushing when:
- pipeline/raw/ is not a clone of the data repo,
- a file looks like a key or password (.env, *.key, *.pem, "secret", "token", ...),
- a file is over GitHub's 100 MB limit,
- a teammate changed the same file (a merge conflict): your data stays
  committed on your computer, and nothing is lost.
Look at the counts printed by the pipeline before saving: whatever you push,
everyone gets.
"""

import argparse
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "pipeline" / "raw"
REPO = "commongrounddata"
CLONE = f"git clone https://github.com/heyitsdae/{REPO}.git pipeline/raw"
MAX_MB = 95  # GitHub refuses files over 100 MB
SECRET = re.compile(r"(^|/)\.env($|\.)|\.(key|pem|p12|pfx)$|secret|token|api[_-]?key|credential|password", re.I)


def git(*args, check=True):
    r = subprocess.run(["git", *args], cwd=RAW, capture_output=True, text=True, encoding="utf-8")
    if check and r.returncode != 0:
        raise SystemExit(f"git {' '.join(args)} failed:\n{(r.stderr or r.stdout).strip()}")
    return r


def blocked(paths):
    """Paths that look like keys or passwords."""
    return [p for p in paths if SECRET.search(p)]


def too_big(sizes):
    """Paths over MAX_MB, from {path: bytes}."""
    return [p for p, n in sizes.items() if n > MAX_MB * 1024 * 1024]


def pull_or_stop():
    """Merge teammates' updates; on a conflict, undo the merge and stop with a plain message."""
    pull = git("pull", "--no-rebase", "--no-edit", check=False)
    if pull.returncode == 0:
        return
    conflicts = git("diff", "--name-only", "--diff-filter=U", check=False).stdout.split()
    if conflicts:
        git("merge", "--abort", check=False)
        raise SystemExit("A teammate changed the same files since your last pull:\n  " + "\n  ".join(conflicts) +
                         "\nYour data is saved on your computer (committed) but not pushed. Ask the team who re-ran "
                         "what, then decide whose version to keep; don't overwrite theirs.")
    raise SystemExit(f"Could not get teammates' updates:\n{(pull.stderr or pull.stdout).strip()}\n"
                     "Your data is committed on your computer; run this again once that's fixed.")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("-m", "--message", help='what changed, e.g. "Re-scraped Google for kadm"')
    ap.add_argument("--check", action="store_true", help="show what would be saved; save nothing")
    args = ap.parse_args()

    if not (RAW / ".git").exists():
        raise SystemExit(f"pipeline/raw is not linked to the data repo. If the folder is empty or missing, run from the repo root:\n  {CLONE}\n"
                         "If it already holds data, see README.md, \"Raw data (team only)\".")
    url = git("remote", "get-url", "origin", check=False).stdout.strip()
    if REPO not in url:
        raise SystemExit(f"pipeline/raw points to {url or 'no remote'}, not the {REPO} data repo; stopping.")

    git("add", "-A")
    changed = [l for l in git("diff", "--cached", "--name-status").stdout.splitlines() if l]
    paths = [l.split("\t")[-1] for l in changed]
    bad = blocked(paths)
    big = too_big({p: (RAW / p).stat().st_size for p in paths if (RAW / p).is_file()})
    if bad or big:
        git("reset", "-q")
        for p in bad:
            print(f"  looks like a key or password, not saved: {p}")
        for p in big:
            print(f"  over {MAX_MB} MB, GitHub would refuse it: {p}")
        raise SystemExit("Nothing saved. Move these files out of pipeline/raw (keys belong in the main repo's .env), then run again.")

    if not changed:
        print("Nothing new to save. Getting teammates' updates...")
        if not args.check:
            pull_or_stop()
            git("push", "-q", "origin", "HEAD")  # also sends anything committed earlier but not pushed
            print("Up to date.")
        return

    print(f"{len(changed)} files new or changed:")
    kinds = {"A": "new", "M": "changed", "D": "deleted"}
    for l in changed[:20]:
        status, p = l.split("\t")[0], l.split("\t")[-1]
        print(f"  {kinds.get(status[0], status):8} {p}")
    if len(changed) > 20:
        print(f"  ... and {len(changed) - 20} more")
    if args.check:
        git("reset", "-q")
        print("--check: nothing saved.")
        return

    git("commit", "-q", "-m", args.message or f"Update raw data ({date.today().isoformat()})")
    pull_or_stop()
    git("push", "-q", "origin", "HEAD")
    print("Saved and pushed to the data repo. Teammates get it with `git pull` inside pipeline/raw.")


if __name__ == "__main__":
    sys.exit(main())
