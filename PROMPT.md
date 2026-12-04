# Coding Agent Wrapped

You are making the user's **Coding Agent Wrapped**: a vertical video (1080×1920, about 80 seconds, with
generated music) about their year with coding agents. It's like a music-streaming year-in-review, but for
the conversations they had with Claude Code, Codex, Pi, Antigravity, Gemini CLI or whatever else they use.
It should be funny and specific to them, and every number in it must be true.

Work from the root of this repository. Personal data never leaves `private/`, which is gitignored. Read
the session logs and never modify them.

## 1. Find the sessions

Each module in `adapters/` reads one agent's logs from its default folder:

| Adapter | Default folder |
|---|---|
| `claude_code` | `~/.claude/projects` |
| `codex` | `~/.codex/sessions` (also reads `.jsonl.zst` archives; needs `zstd`) |
| `pi` | `~/.pi/agent/sessions` |
| `antigravity` | `~/.gemini` (the `brain/*/…/transcript_full.jsonl` files) |
| `gemini_cli` | `~/.gemini/tmp` |

Ask the user which agents they use and whether their logs are anywhere other than these folders (backups,
another machine, tarballs). Extract archives into `private/raw/`. If they use an agent that has no adapter:

1. Find its session files and read a few, so you understand the layout and record types first.
2. Copy `adapters/pi.py` (the smallest adapter) and fill a session with `new_session()`, `response()`,
   `prompt()` and the token counters. Only count tokens the logs actually report; never estimate them.
3. Register it in `adapters/__init__.py`.

## 2. Collect and count

```
python3 collect.py                                   # every default folder
python3 collect.py codex=/backup/codex pi=~/pi       # or name the agents and roots yourself
python3 wrapped.py 2026 <first name>                 # -> private/stats.json
```

`collect.py` writes `private/sessions.jsonl` (one normalized session per line) and reports lines it could
not parse and archives it could only partly read. Pass those numbers on to the user. Default to the
current year. If most of the data falls in another year, tell the user and ask which year they want.

## 3. Find the jokes

Read `private/stats.json`, then dig through `private/sessions.jsonl` with your own short scripts for
whatever stands out about this person. Good wrapped moments are specific and checkable:

- Totals: tokens (and how much of that was cache re-reads), sessions, messages, active days, streaks.
- The lineup: which agent got the most work, and which one got dropped after a trial.
- Habits: peak hour, the 2 AM sessions, the busiest day, how fast usage grew from month to month.
- Their voice: most-sent short messages ("continue", "yes"), typos, filler words, prompts that open
  with "Okay" (people who dictate), please vs. swear words (never spell the swear words out on screen).
- Automation: sessions started by scripts, the line their scripts repeat, agents briefing other agents.
- What the agents did: their most-used tools, and how often they slept or waited.

Rules:

- **Every number must come from the data.** Check each claim with a query before it goes in the story.
  If you can't back up a joke with data, cut it.
- Messages in the logs are not all typed by the user. Orchestrators, scripts and other agents send
  messages too. Say "messages", not "your prompts", unless you have separated them.
- Don't show prompt text that leaks client names, secrets, private people or anything embarrassing
  beyond swearing. Short generic phrases ("continue", "try again") are fine. Ask the user if unsure.
- End with a persona (a funny title for how this person works with agents) and the summary card.

## 4. Write the story

Write `private/story.json`. The film plays the cards in order. Each card lasts a whole number of
`bars` (1 bar = 2 seconds at 120 BPM); 3 bars suits most cards, 4 the persona and 5 the summary.
Aim for 11 to 14 cards. `theme` picks one of six colour palettes (0 to 5), and neighbouring cards should
differ. Mark the second card `"drop": true`: the music comes in fully there. Keep caption lines under
about 30 characters.

```jsonc
{
  "title": "CODING AGENT WRAPPED", "handle": "2026", "year": 2026,
  "cards": [
    { "type": "intro", "bars": 3, "theme": 0, "kicker": "$ wrapped --year 2026", "year": 2026,
      "title": ["Your year with", "coding agents"], "agents": ["codex", "claude"] },
    { "type": "number", "bars": 3, "theme": 3, "drop": true, "kicker": "Tokens", "value": 4200000000,
      "format": "compact", "unit": "tokens", "caption": ["line one", "line two"] },
    { "type": "bars", "bars": 3, "theme": 1, "kicker": "…", "title": ["…"], "format": "compact",
      "items": [{ "label": "Codex", "value": 2600000000, "note": "optional small line" }], "caption": ["…"] },
    { "type": "calendar", "bars": 3, "theme": 4, "kicker": "…", "title": ["…"], "year": 2026,
      "days": { "2026-03-14": 212 }, "highlight": "2026-03-14", "caption": ["…"] },
    { "type": "clock", "bars": 3, "theme": 2, "kicker": "…", "title": ["…"], "hours": [/* 24 counts */], "caption": ["…"] },
    { "type": "chat", "bars": 3, "theme": 5, "kicker": "…", "title": ["…"],
      "messages": [{ "text": "continue", "count": 61 }, { "from": "agent", "text": "Continuing." }], "caption": ["…"] },
    { "type": "words", "bars": 3, "theme": 0, "kicker": "…", "title": ["…"], "words": [["like", 2210]], "caption": ["…"] },
    { "type": "versus", "bars": 3, "theme": 1, "kicker": "…", "title": ["…"],
      "left": { "label": "\"please\"", "value": 340 }, "right": { "label": "swear words", "value": 58 }, "caption": ["…"] },
    { "type": "persona", "bars": 4, "theme": 5, "kicker": "Your agent personality", "name": ["THE", "NIGHT", "SHIFT"],
      "traits": ["four short true facts"], "caption": ["…"] },
    { "type": "summary", "bars": 5, "theme": 0, "kicker": "…", "title": ["2026, wrapped"],
      "stats": [{ "label": "Tokens", "value": "4.2B" }], "caption": ["Make yours:", "point your agent here"],
      "link": "github.com/zazencodes/coding-agent-wrapped" }
  ]
}
```

End on the summary card exactly as shown: the caption "Make yours: point your agent here" and the
`link` to this repository, so whoever watches the video can make their own.

`number.format` can be `compact` (4.2B), `int` (1,204) or `raw`. Copy `days` from
`stats.time.by_day` and `hours` from `stats.time.by_hour`. The summary takes eight stats.

## 5. Music, frames, video

```
npm install                    # Playwright (Chromium), once
uv run music.py                # private/music.wav: synth-pop at 120 BPM, cut to the cards
node render.mjs --sheet        # private/renders/sheet.png: two frames per card
node render.mjs --frame 12.5   # one frame at full size
node render.mjs                # private/renders/coding-agent-wrapped-<year>.mp4
```

Look at the contact sheet before you render the full video. Check that no text is cut off or wraps
badly, that every number reads at phone size, and that each card has a punchline. Fix the story (or
`film/index.html`) and look again. After the full render, check the encoded file:

```
ffmpeg -i private/renders/coding-agent-wrapped-2026.mp4 -vf "fps=1,scale=270:-2,tile=10x9" -frames:v 1 private/renders/master-sheet.png
```

Give the user the video's path, its length, and a list of every stat and joke it uses with where each
one came from. Also list anything the logs couldn't tell you, such as missing months, damaged files
or agents with no token counts.
