"""The one session shape every adapter returns.

An adapter is a module in this folder with three things:

    NAME = "Claude Code"                 # shown in the film
    def files(root: Path) -> list[Path]  # every session file under root
    def parse(path: Path) -> list[dict]  # sessions built with new_session() from one file

Lines that fail to parse are skipped and counted, never fatal: archived logs
sometimes hold a torn or null-filled line.
"""

import json
import os
import subprocess
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

PROMPT_KEEP = 3000  # characters of each prompt kept for the story step


def new_session(agent, sid, path):
    return {
        "agent": agent,
        "id": sid,
        "file": str(path),
        "cwd": None,
        "kind": "main",          # main | subagent | automated
        "start": None,
        "end": None,
        "models": Counter(),     # model -> responses
        "tokens": Counter(),     # input, cache_read, cache_write, output
        "tools": Counter(),      # tool name -> calls
        "prompts": [],           # [{"t": iso, "len": n, "text": first PROMPT_KEEP chars}]
        "slash": Counter(),      # slash command -> uses
        "interrupts": 0,
        "images": 0,
        "hours": Counter(),      # local "YYYY-MM-DDTHH" -> model responses
        "bad_lines": 0,
        "damaged": False,        # the file itself could not be read to the end
    }


def iso(value):
    """Any timestamp (ISO string, epoch s or ms) -> aware UTC datetime."""
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(value / 1000 if value > 1e11 else value, timezone.utc)
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)


def touch(s, when):
    """Widen the session's time span to include `when`."""
    if when is None:
        return
    t = when.isoformat()
    if s["start"] is None or t < s["start"]:
        s["start"] = t
    if s["end"] is None or t > s["end"]:
        s["end"] = t


def response(s, when, model):
    """Record one model response."""
    touch(s, when)
    if model:
        s["models"][model] += 1
    if when is not None:
        s["hours"][when.astimezone().strftime("%Y-%m-%dT%H")] += 1


def prompt(s, when, text):
    touch(s, when)
    s["prompts"].append({"t": when.isoformat() if when else None, "len": len(text), "text": text[:PROMPT_KEEP]})


def lines(path, s):
    """Yield raw text lines of a .jsonl or .jsonl.zst file. A corrupt archive yields what decodes and is flagged."""
    path = Path(path)
    if path.suffix == ".zst":
        proc = subprocess.Popen(["zstd", "-dcq", str(path)], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        for raw in proc.stdout:
            yield raw.decode("utf-8", "replace")
        if proc.wait() != 0:
            s["damaged"] = True
    else:
        with open(path, encoding="utf-8", errors="replace") as f:
            yield from f


def records(path, s, needles=None):
    """Parsed JSON objects of a JSONL file. Lines without any of `needles` are skipped unparsed (speed)."""
    for line in lines(path, s):
        if needles and not any(n in line for n in needles):
            continue
        try:
            yield json.loads(line)
        except ValueError:
            s["bad_lines"] += 1


def walk(root, pattern):
    """Files matching pattern under root, ignoring macOS AppleDouble '._' files."""
    return sorted(p for p in Path(root).rglob(pattern) if not p.name.startswith("._") and p.is_file())


def text_of(content):
    """Plain text of a message content that is a string or a list of typed blocks."""
    if isinstance(content, str):
        return content
    return "\n".join(b.get("text", "") for b in content or [] if isinstance(b, dict) and b.get("type") in ("text", "input_text"))
