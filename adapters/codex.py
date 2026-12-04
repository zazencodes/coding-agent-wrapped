"""Codex CLI / Desktop: ~/.codex/sessions/YYYY/MM/DD/rollout-*.jsonl (archives may be .jsonl.zst)."""

from .common import iso, new_session, prompt, records, response, text_of, touch, walk

NAME = "Codex"
DEFAULT_ROOT = "~/.codex/sessions"

NEEDLES = ('"token_count"', '"UserMessage"', '"user_message"', '"session_meta"', '"turn_context"',
           '"function_call"', '"custom_tool_call"', '"turn_aborted"')


def files(root):
    return walk(root, "rollout-*.jsonl") + walk(root, "rollout-*.jsonl.zst")


def parse(path):
    s = new_session(NAME, path.name.split(".")[0][-36:], path)
    model = None
    best = None
    last_total = None
    items, events = [], []
    for d in records(path, s, NEEDLES):
        p = d.get("payload") or {}
        kind, ptype = d.get("type"), p.get("type")
        when = iso(d.get("timestamp"))
        if kind == "session_meta":
            s["id"] = p.get("id") or s["id"]
            s["cwd"] = p.get("cwd")
            src = p.get("source")
            if p.get("originator") == "codex_exec" or src == "exec":
                s["kind"] = "automated"
            if isinstance(src, dict) or p.get("thread_source") == "subagent":
                s["kind"] = "subagent"
            touch(s, iso(p.get("timestamp")))
        elif kind == "turn_context":
            model = p.get("model") or model
            s["cwd"] = s["cwd"] or p.get("cwd")
        elif ptype == "token_count":
            total = ((p.get("info") or {}).get("total_token_usage")) or None
            if total and total.get("total_tokens") != last_total:
                last_total = total.get("total_tokens")
                response(s, when, model)
                if best is None or total.get("total_tokens", 0) >= best.get("total_tokens", 0):
                    best = total
        elif ptype in ("function_call", "custom_tool_call"):
            name = p.get("name")
            if p.get("namespace"):
                name = f"{p['namespace']}.{name}"
            s["tools"][name] += 1
        elif ptype == "turn_aborted":
            if p.get("reason") == "interrupted":
                s["interrupts"] += 1
        elif ptype == "item_completed" and (p.get("item") or {}).get("type") == "UserMessage":
            items.append((when, text_of([{"type": "text", **c} for c in p["item"].get("content") or [] if c.get("type") == "text"])))
        elif ptype == "user_message":
            events.append((when, p.get("message") or ""))
    for when, text in items or events:  # newer logs carry both; UserMessage items are canonical
        text = text.strip()
        if text:
            prompt(s, when, text)
    if best:
        cached = best.get("cached_input_tokens") or 0
        write = best.get("cache_write_input_tokens") or 0
        s["tokens"]["input"] += max((best.get("input_tokens") or 0) - cached - write, 0)
        s["tokens"]["cache_read"] += cached
        s["tokens"]["cache_write"] += write
        s["tokens"]["output"] += best.get("output_tokens") or 0
    return [s]
