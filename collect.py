"""Read every agent's session logs into private/sessions.jsonl, one normalized session per line.

    python3 collect.py                                  # each agent's default folder
    python3 collect.py codex=/backup/codex pi=~/pi      # override roots; only the agents named are read

Read-only on the session folders. Needs `zstd` on PATH only for .jsonl.zst archives.
"""

import json
import sys
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

from adapters import ALL

OUT = Path(__file__).parent / "private" / "sessions.jsonl"


def work(job):
    key, path = job
    return ALL[key].parse(Path(path))


def size(s):
    return (sum(s["tokens"].values()), len(s["prompts"]), s["end"] or "")


def main(args):
    roots = dict(a.split("=", 1) for a in args) if args else {k: m.DEFAULT_ROOT for k, m in ALL.items()}
    jobs = []
    for key, root in roots.items():
        root = Path(root).expanduser()
        if key not in ALL:
            sys.exit(f"unknown agent {key!r}; adapters: {', '.join(ALL)}")
        if not root.exists():
            print(f"{key}: {root} does not exist, skipped")
            continue
        found = ALL[key].files(root)
        print(f"{key}: {len(found)} files in {root}")
        jobs += [(key, str(p)) for p in found]
    jobs.sort(key=lambda j: -Path(j[1]).stat().st_size)  # biggest first keeps the pool busy
    best = {}
    bad = Counter()
    damaged = []
    with Pool() as pool:
        for i, sessions in enumerate(pool.imap_unordered(work, jobs, chunksize=1)):
            for s in sessions:
                bad[s["agent"]] += s["bad_lines"]
                if s["damaged"]:
                    damaged.append(s["file"])
                k = (s["agent"], s["id"])  # the same session can be archived twice (.jsonl and .jsonl.zst)
                if k not in best or size(s) > size(best[k]):
                    best[k] = s
            if i % 200 == 0:
                print(f"\r{i}/{len(jobs)} files", end="", flush=True)
    OUT.parent.mkdir(exist_ok=True)
    with open(OUT, "w") as f:
        for s in sorted(best.values(), key=lambda s: s["start"] or ""):
            f.write(json.dumps(s) + "\n")
    print(f"\r{len(best)} sessions -> {OUT}")
    for agent, n in bad.items():
        if n:
            print(f"{agent}: skipped {n} unreadable lines")
    for path in damaged:
        print(f"damaged, read up to the damage: {path}")


if __name__ == "__main__":
    main(sys.argv[1:])
