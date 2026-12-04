"""Pi coding agent: ~/.pi/agent/sessions/<cwd>/<timestamp>_<id>.jsonl."""

import re

from .common import iso, new_session, prompt, records, response, text_of, touch, walk

NAME = "Pi"
DEFAULT_ROOT = "~/.pi/agent/sessions"

SKILL = re.compile(r'^<skill name="([\w:-]+)"')


def files(root):
    return walk(root, "*.jsonl")


def parse(path):
    s = new_session(NAME, path.stem.split("_")[-1], path)
    for d in records(path, s):
        when = iso(d.get("timestamp"))
        if d.get("type") == "session":
            s["id"] = d.get("id") or s["id"]
            s["cwd"] = d.get("cwd")
            touch(s, when)
            continue
        m = d.get("message") or {}
        role = m.get("role")
        if role == "assistant":
            for b in m.get("content") or []:
                if b.get("type") == "toolCall":
                    s["tools"][b.get("name")] += 1
            if m.get("stopReason") == "aborted":
                s["interrupts"] += 1
            u = m.get("usage") or {}
            s["tokens"]["input"] += u.get("input") or 0
            s["tokens"]["cache_read"] += u.get("cacheRead") or 0
            s["tokens"]["cache_write"] += u.get("cacheWrite") or 0
            s["tokens"]["output"] += u.get("output") or 0
            response(s, when, m.get("model"))
        elif role == "user":
            content = m.get("content")
            if isinstance(content, list):
                s["images"] += sum(1 for b in content if b.get("type") == "image")
            text = text_of(content).strip()
            if sk := SKILL.match(text):
                s["slash"][sk.group(1)] += 1
                touch(s, when)
            elif text:
                prompt(s, when, text)
    return [s]
