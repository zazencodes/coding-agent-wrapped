"""Gemini CLI: ~/.gemini/tmp/<project>/chats/session-*.jsonl."""

from .common import iso, new_session, prompt, records, response, text_of, touch, walk

NAME = "Gemini CLI"
DEFAULT_ROOT = "~/.gemini/tmp"


def files(root):
    return walk(root, "session-*.jsonl")


def parse(path):
    s = new_session(NAME, path.stem, path)
    s["cwd"] = path.parents[1].name
    for d in records(path, s):
        when = iso(d.get("timestamp") or d.get("startTime"))
        kind = d.get("type")
        if "sessionId" in d:
            s["id"] = d["sessionId"]
            touch(s, when)
        elif kind == "user":
            text = text_of([{"type": "text", **b} for b in d.get("content") or []] if isinstance(d.get("content"), list) else d.get("content")).strip()
            if text.startswith("/"):
                s["slash"][text[1:].split()[0]] += 1
                touch(s, when)
            elif text:
                prompt(s, when, text)
        elif kind == "info" and "cancelled" in str(d.get("content", "")).lower():
            s["interrupts"] += 1
        elif kind == "gemini":
            t = d.get("tokens") or {}
            cached = t.get("cached") or 0
            s["tokens"]["input"] += (t.get("input") or 0) - cached
            s["tokens"]["cache_read"] += cached
            s["tokens"]["output"] += (t.get("output") or 0) + (t.get("thoughts") or 0)
            for call in d.get("toolCalls") or []:
                s["tools"][call.get("name")] += 1
            response(s, when, d.get("model"))
    return [s]
