"""Claude Code: ~/.claude/projects/<project>/<session>.jsonl, subagents in <session>/subagents/*.jsonl."""

import re

from .common import iso, new_session, prompt, records, response, text_of, touch, walk

NAME = "Claude Code"
DEFAULT_ROOT = "~/.claude/projects"

SLASH = re.compile(r"<command-name>/?([\w:-]+)</command-name>")


def files(root):
    return walk(root, "*.jsonl")


def parse(path):
    sub = path.parent.name == "subagents"
    s = new_session(NAME, path.stem if not sub else f"{path.parent.parent.name}/{path.stem}", path)
    s["kind"] = "subagent" if sub else "main"
    seen = set()
    for d in records(path, s, ('"assistant"', '"user"')):
        kind = d.get("type")
        when = iso(d.get("timestamp"))
        s["cwd"] = s["cwd"] or d.get("cwd")
        if d.get("entrypoint", "").startswith("sdk"):
            s["kind"] = "automated"
        msg = d.get("message") or {}
        if kind == "assistant":
            mid = msg.get("id") or d.get("uuid")
            for block in msg.get("content") or []:
                if isinstance(block, dict) and block.get("type") == "tool_use":
                    s["tools"][block.get("name")] += 1
            if mid in seen:  # one API message is split over several lines, each repeating usage
                continue
            seen.add(mid)
            model = msg.get("model")
            if model == "<synthetic>":
                continue
            response(s, when, model)
            u = msg.get("usage") or {}
            s["tokens"]["input"] += u.get("input_tokens") or 0
            s["tokens"]["cache_read"] += u.get("cache_read_input_tokens") or 0
            s["tokens"]["cache_write"] += u.get("cache_creation_input_tokens") or 0
            s["tokens"]["output"] += u.get("output_tokens") or 0
        elif kind == "user" and not d.get("isMeta") and not sub:
            content = msg.get("content")
            if isinstance(content, list) and any(isinstance(b, dict) and b.get("type") == "tool_result" for b in content):
                touch(s, when)
                continue
            text = text_of(content).strip()
            if d.get("imagePasteIds"):
                s["images"] += len(d["imagePasteIds"])
            if not text:
                continue
            if text.startswith("[Request interrupted by user"):
                s["interrupts"] += 1
            elif m := SLASH.search(text):
                s["slash"][m.group(1)] += 1
                touch(s, when)
            elif text.startswith("<") and not text.lstrip().startswith("<pasted_content"):
                touch(s, when)  # hook output, task notifications, command stdout
            else:
                prompt(s, when, text)
    return [s]
