# Coding Agent Wrapped

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-GPLv3-blue" alt="License: GPLv3"></a>
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/Node-20%2B-5FA04E?logo=nodedotjs&logoColor=white" alt="Node 20+">
  <img src="https://img.shields.io/badge/ffmpeg-required-007808?logo=ffmpeg&logoColor=white" alt="ffmpeg required">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Claude%20Code-ready-D97757?logo=claude&logoColor=white" alt="Claude Code ready">
  <img src="https://img.shields.io/badge/Codex-ready-412991?logo=openai&logoColor=white" alt="Codex ready">
  <img src="https://img.shields.io/badge/Pi-ready-111111" alt="Pi ready">
  <img src="https://img.shields.io/badge/Antigravity-ready-4285F4?logo=google&logoColor=white" alt="Antigravity ready">
  <img src="https://img.shields.io/badge/Gemini%20CLI-ready-8E75B2?logo=googlegemini&logoColor=white" alt="Gemini CLI ready">
</p>

https://github.com/user-attachments/assets/db55b531-7e5d-4c9c-bb61-6d6c7b540f50

Your year with coding agents, as a vertical video: tokens burned, when you work, what you keep
typing, how polite you are, and what kind of agent boss you turned out to be. It renders at
1080×1920 with music it generates itself, ready to post.

## Make yours

Clone this repo, open your coding agent in it and say:

> Follow PROMPT.md and make my Coding Agent Wrapped.

[PROMPT.md](PROMPT.md) is the whole method. Your agent finds your session logs, counts what's in
them, writes jokes that the data backs up, synthesizes the music and renders the video. Every number
on screen comes from your own logs.

It reads Claude Code, Codex, Pi, Antigravity and Gemini CLI out of the box. For another agent, your
agent can add an adapter in about 50 lines: copy `adapters/pi.py`.

## What it runs

```
python3 collect.py           # read your session logs  -> private/sessions.jsonl
python3 wrapped.py 2026 Sam  # count everything        -> private/stats.json
                             # your agent writes the story -> private/story.json
uv run music.py              # synthesize the music    -> private/music.wav
node render.mjs              # render the video        -> private/renders/coding-agent-wrapped-2026.mp4
```

Needs Python 3.10+, [uv](https://docs.astral.sh/uv/), Node 20+ (`npm install` once), ffmpeg, and
`zstd` if your Codex sessions are archived as `.jsonl.zst`. Your logs are only read, never changed.
Everything it extracts stays in `private/`, which git ignores.

## License

[GPLv3](LICENSE). You can use, modify and share this code, and any version you distribute must also be released under GPLv3.
The fonts are Geist and Geist Mono, under the SIL Open Font License (`film/fonts/OFL-Geist.txt`).

<p align="center">
  <a href="https://zazencodes.com/?utm_source=github&utm_medium=referral&utm_campaign=coding-agent-wrapped">
    <img
      src="docs/assets/zazencodes-banner.png"
      alt="ZazenCodes — Engineering for the Agentic Era"
      width="100%"
    >
  </a>
  <br>
  Created by <a href="https://zazencodes.com/">ZazenCodes</a>
</p>
