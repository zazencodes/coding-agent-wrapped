"""Antigravity (IDE and agy CLI): ~/.gemini/antigravity*/brain/<id>/.system_generated/logs/transcript_full.jsonl.

The same conversations also live as protobuf blobs in conversations/<id>.db; the
transcript JSONL carries everything the wrapped needs, so the .db files are not read.
"""

import re

from .common import iso, new_session, prompt, records, response, walk

NAME = "Antigravity"
DEFAULT_ROOT = "~/.gemini"

REQUEST = re.compile(r"^<USER_REQUEST>\s*(.*?)\s*(</USER_REQUEST>.*)?$", re.S)


def files(root):
    return walk(root, "transcript_full.jsonl")


def parse(path):
    brain = path.parents[2]
    s = new_session(NAME, brain.name, path)
    for d in records(path, s):
        when = iso(d.get("created_at"))
        kind = d.get("type")
        if kind == "USER_INPUT":
            text = d.get("content") or ""
            m = REQUEST.match(text)
            text = (m.group(1) if m else text).strip()
            s["images"] += len(d.get("media") or [])
            if text.startswith("/"):
                s["slash"][text[1:].split()[0]] += 1
                text = text.split(None, 1)[1] if " " in text else ""
            if text:
                prompt(s, when, text)
        elif kind in ("PLANNER_RESPONSE", "CHECKPOINT") and "input_tokens" in d:
            s["tokens"]["input"] += d.get("input_tokens") or 0
            s["tokens"]["cache_read"] += d.get("cache_read_tokens") or 0
            s["tokens"]["output"] += d.get("output_tokens") or 0
            for call in d.get("tool_calls") or []:
                s["tools"][call.get("name")] += 1
            response(s, when, d.get("model"))
    return [s]
