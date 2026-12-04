"""Turn private/sessions.jsonl into private/stats.json: the numbers the story is written from.

    python3 wrapped.py 2026 [Sam]

Everything here is counting. The jokes are written by the agent in the story step (PROMPT.md).
"""

import json
import re
import sys
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

HERE = Path(__file__).parent
SESSIONS = HERE / "private" / "sessions.jsonl"
OUT = HERE / "private" / "stats.json"

SCRIPTED_MIN = 15  # a first prompt that opens this many sessions word-for-word came from a script
WORD = re.compile(r"[a-z][a-z']+")
STOP = set("""a about above after again all also am an and any are as at be because been before being below
between both but by can could did do does doing don't done down during each even few for from further get got had
has have having he her here hers him his how i i'm i've if in into is isn't it it's its itself just let let's like
me more most my no nor not now of off on once only or other our out over own same she should so some such than that
that's the their them then there these they this those through to too under until up us very was we were what when
where which while who whom why will with would you your yours you're yourself it'll we'll i'll there's what's can't
won't didn't doesn't then make sure use using want need one two new way also into via etc""".split())
# Each pattern is counted as matches across all prompts (word boundaries, lowercase).
POLITE = {"please": r"\bplease\b", "thanks": r"\bthank(s| you)\b", "sorry": r"\bsorry\b", "perfect": r"\bperfect\b",
          "great job": r"\bgreat (job|work)\b"}
GRUMPY = {"swear words": r"\b(fuck\w*|shit\w*|bullshit|damn\w*|goddamn\w*|crap\w*|wtf|bitch\w*|asshole\w*|piss\w*)\b",
          "f-words": r"\bfuck\w*", "shit": r"\bshit\w*", "what the fuck": r"\bwhat the fuck\b", "wtf": r"\bwtf\b",
          "try again": r"\btry again\b", "revert": r"\b(revert|undo)\b", "why did you": r"\bwhy did you\b",
          "dude": r"\bdude\b"}
FILLERS = {"like": r"\blike\b", "actually": r"\bactually\b", "kind of": r"\bkind of\b", "basically": r"\bbasically\b",
           "just": r"\bjust\b", "literally": r"\bliterally\b"}
OPENERS = {"okay": r"^(okay|ok)\b", "yeah": r"^yeah\b", "all right": r"^(all right|alright)\b", "so": r"^so\b",
           "no": r"^no\b", "hey": r"^hey\b"}


def local(iso):
    return datetime.fromisoformat(iso).astimezone()


def count(texts, patterns):
    return {k: sum(len(re.findall(rx, t)) for t in texts) for k, rx in patterns.items()}


def main(year, name=None):
    sessions = [json.loads(l) for l in open(SESSIONS)]
    sessions = [s for s in sessions if s["start"] and local(s["start"]).year == year]

    openers = Counter(s["prompts"][0]["text"][:80] for s in sessions if s["prompts"])
    scripted = {k for k, n in openers.items() if n >= SCRIPTED_MIN}
    for s in sessions:
        if s["kind"] == "main" and s["prompts"] and s["prompts"][0]["text"][:80] in scripted:
            s["kind"] = "automated"

    agents = defaultdict(lambda: {"sessions": Counter(), "prompts": 0, "tokens": Counter(), "responses": 0,
                                  "models": Counter(), "tools": Counter(), "interrupts": 0, "first": None, "last": None})
    for s in sessions:
        a = agents[s["agent"]]
        a["sessions"][s["kind"]] += 1
        a["tokens"].update(s["tokens"])
        a["responses"] += sum(s["models"].values())
        a["models"].update(s["models"])
        a["tools"].update(s["tools"])
        a["interrupts"] += s["interrupts"]
        if s["kind"] == "main":
            a["prompts"] += len(s["prompts"])
        a["first"] = min(a["first"] or s["start"], s["start"])
        a["last"] = max(a["last"] or s["end"], s["end"])

    human = [s for s in sessions if s["kind"] == "main"]
    prompts = [p for s in human for p in s["prompts"] if p["t"]]
    texts = [p["text"].lower() for p in prompts]

    by_day = Counter(local(p["t"]).date().isoformat() for p in prompts)
    by_hour = Counter(local(p["t"]).hour for p in prompts)
    by_weekday = Counter(local(p["t"]).strftime("%A") for p in prompts)
    by_month = Counter(local(p["t"]).strftime("%Y-%m") for p in prompts)
    agent_hours = Counter()
    for s in sessions:
        for h, n in s["hours"].items():
            agent_hours[h] += n

    days = sorted(by_day)
    streak, best, prev = 0, (0, None), None
    for d in days:
        d = date.fromisoformat(d)
        streak = streak + 1 if prev and d - prev == timedelta(days=1) else 1
        if streak > best[0]:
            best = (streak, d.isoformat())
        prev = d

    night = [p for p in prompts if 0 <= local(p["t"]).hour < 5]
    latest = max(night, key=lambda p: (local(p["t"]).hour, local(p["t"]).minute), default=None)

    words = Counter(w for t in texts for w in WORD.findall(t) if w not in STOP and len(w) > 2)
    short = Counter(p["text"].strip().lower().rstrip(".!") for p in prompts if p["len"] <= 20)
    longest = max(prompts, key=lambda p: p["len"])
    first_words = Counter(re.sub(r"\W+$", "", t.split()[0]) for t in texts if t.split())

    sessions_by_len = sorted(sessions, key=lambda s: datetime.fromisoformat(s["end"]) - datetime.fromisoformat(s["start"]))
    marathon = sessions_by_len[-1]
    biggest = max(sessions, key=lambda s: sum(s["tokens"].values()))
    projects = Counter()
    for s in human:
        projects[Path(s["cwd"]).name if s["cwd"] else "?"] += len(s["prompts"])

    tools = Counter()
    for a in agents.values():
        tools.update(a["tools"])
    slash = Counter()
    for s in sessions:
        slash.update(s["slash"])

    tokens = Counter()
    for a in agents.values():
        tokens.update(a["tokens"])

    stats = {
        "year": year,
        "generated": datetime.now().astimezone().isoformat(timespec="seconds"),
        "totals": {
            "tokens": sum(tokens.values()),
            "tokens_by_kind": tokens,
            "sessions": len(sessions),
            "sessions_by_kind": Counter(s["kind"] for s in sessions),
            "prompts": len(prompts),
            "prompt_chars": sum(p["len"] for p in prompts),
            "responses": sum(a["responses"] for a in agents.values()),
            "tool_calls": sum(tools.values()),
            "interrupts": sum(s["interrupts"] for s in sessions),
            "images": sum(s["images"] for s in sessions),
            "active_days": len(by_day),
            "projects": len(projects),
        },
        "agents": {k: {**v, "share_tokens": sum(v["tokens"].values()) / max(sum(tokens.values()), 1),
                       "models": dict(v["models"].most_common(5)), "tools": dict(v["tools"].most_common(8))}
                   for k, v in sorted(agents.items(), key=lambda kv: -sum(kv[1]["tokens"].values()))},
        "time": {
            "by_hour": [by_hour[h] for h in range(24)],
            "by_weekday": by_weekday,
            "by_month": dict(sorted(by_month.items())),
            "by_day": dict(sorted(by_day.items())),
            "busiest_day": by_day.most_common(1)[0],
            "longest_streak": {"days": best[0], "ending": best[1]},
            "night_prompts": len(night),
            "latest_prompt": latest and {"t": local(latest["t"]).isoformat(), "text": latest["text"][:200]},
            "agent_busiest_hour": agent_hours.most_common(1)[0],
        },
        "prompts": {
            "avg_chars": sum(p["len"] for p in prompts) / max(len(prompts), 1),
            "longest_chars": longest["len"],
            "longest_preview": longest["text"][:300],
            "top_words": words.most_common(60),
            "top_short": short.most_common(25),
            "top_first_words": first_words.most_common(15),
            "polite": count(texts, POLITE),
            "grumpy": count(texts, GRUMPY),
            "fillers": count(texts, FILLERS),
            "openers": count([t.lstrip() for t in texts], OPENERS),
            "name_mentions": name and {"name": name, "prompts": sum(1 for p in prompts if re.search(rf"\b{re.escape(name)}\b", p["text"]))},
            "questions": sum(1 for t in texts if t.rstrip().endswith("?")),
            "shouting": sum(1 for p in prompts if len(p["text"]) > 8 and p["text"].isupper()),
            "exclaims": sum(t.count("!") for t in texts),
        },
        "scripted_openers": [[k[:60], openers[k]] for k in sorted(scripted, key=lambda k: -openers[k])],
        "tools": tools.most_common(25),
        "slash": slash.most_common(15),
        "projects": projects.most_common(15),
        "marathon": {"agent": marathon["agent"], "start": marathon["start"], "end": marathon["end"],
                     "prompts": len(marathon["prompts"]), "project": Path(marathon["cwd"] or "?").name},
        "biggest_session": {"agent": biggest["agent"], "tokens": sum(biggest["tokens"].values()),
                            "prompts": len(biggest["prompts"]), "project": Path(biggest["cwd"] or "?").name,
                            "start": biggest["start"]},
    }
    OUT.write_text(json.dumps(stats, indent=1, default=str))
    print(f"{year}: {len(sessions)} sessions, {len(prompts)} prompts, {stats['totals']['tokens']:,} tokens -> {OUT}")


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        sys.exit("usage: python3 wrapped.py <year> [your first name, to count prompts that talk about you]")
    main(int(sys.argv[1]), *sys.argv[2:])
