// Render film/index.html with private/story.json into a vertical video.
//
//   node render.mjs --frame 12.5   one frame        -> private/renders/frame-12.500.png
//   node render.mjs --sheet        two frames a card -> private/renders/sheet.png
//   node render.mjs                full film + music -> private/renders/coding-agent-wrapped-<year>.mp4
//
// The film is a pure function of time: window.seek(t) paints frame t, window.FILM = { fps, duration }.

import { chromium } from "playwright";
import { spawn } from "node:child_process";
import { existsSync, mkdirSync, readFileSync, rmSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const W = 1080, H = 1920;
const here = dirname(fileURLToPath(import.meta.url));
const storyFile = join(here, "private", "story.json");
const music = join(here, "private", "music.wav");
const out = join(here, "private", "renders");
const [mode, arg] = process.argv.slice(2);
if (mode && !["--frame", "--sheet"].includes(mode)) throw new Error(`unknown option ${mode}`);
if (!existsSync(storyFile)) throw new Error(`missing ${storyFile}: write the story first (PROMPT.md)`);
const story = JSON.parse(readFileSync(storyFile, "utf8"));
mkdirSync(out, { recursive: true });

function run(cmd, args, stdin = false) {
  const child = spawn(cmd, args, { stdio: [stdin ? "pipe" : "ignore", "inherit", "inherit"] });
  const done = new Promise((ok, fail) => child.on("close", (code) => (code === 0 ? ok() : fail(new Error(`${cmd} exited ${code}`)))));
  return { child, done };
}

const browser = await chromium.launch();
try {
  const page = await browser.newPage({ viewport: { width: W, height: H } });
  const errors = [];
  page.on("pageerror", (e) => errors.push(e));
  await page.addInitScript((s) => { window.STORY = s; }, story);
  const url = pathToFileURL(join(here, "film", "index.html"));
  url.search = new URLSearchParams({ w: W, h: H });
  await page.goto(url.href);
  await page.waitForFunction(() => window.FILM && typeof window.seek === "function");
  await page.evaluate(() => document.fonts.ready);
  if (errors.length) throw errors[0];
  const film = await page.evaluate(() => window.FILM);
  const seek = async (t) => {
    await page.evaluate((t) => window.seek(t), t);
    if (errors.length) throw errors[0];
  };

  if (mode === "--frame") {
    const t = Number(arg);
    if (!Number.isFinite(t)) throw new Error("--frame needs a time in seconds");
    await seek(t);
    const file = join(out, `frame-${t.toFixed(3)}.png`);
    await page.screenshot({ path: file });
    console.log(file);
  } else if (mode === "--sheet") {
    const cards = await page.evaluate(() => window.CARDS);
    const dir = join(out, "sheet");
    rmSync(dir, { recursive: true, force: true });
    mkdirSync(dir);
    let i = 0;
    for (const c of cards) {
      for (const f of [0.35, 0.92]) {
        await seek(c.start + c.dur * f);
        await page.screenshot({ path: join(dir, `${String(i++).padStart(4, "0")}.png`) });
      }
    }
    const file = join(out, "sheet.png");
    await run("ffmpeg", ["-y", "-v", "error", "-framerate", "1", "-i", join(dir, "%04d.png"),
      "-vf", `scale=360:-2,tile=8x${Math.ceil(i / 8)}:padding=6:margin=6:color=0x222222`, "-frames:v", "1", "-update", "1", file]).done;
    console.log(`${file} (${cards.length} cards, two frames each, left to right)`);
  } else {
    if (!existsSync(music)) throw new Error(`missing ${music}: run music.py first`);
    const file = join(out, `coding-agent-wrapped-${story.year}.mp4`);
    const ff = run("ffmpeg", ["-y", "-v", "error", "-f", "image2pipe", "-framerate", String(film.fps), "-i", "-",
      "-i", music, "-c:a", "aac", "-b:a", "256k", "-shortest",
      "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-pix_fmt", "yuv420p", "-movflags", "+faststart", file], true);
    const frames = Math.round(film.duration * film.fps);
    for (let i = 0; i < frames; i++) {
      await seek(i / film.fps);
      const png = await page.screenshot({ type: "png" });
      if (!ff.child.stdin.write(png)) await new Promise((ok) => ff.child.stdin.once("drain", ok));
      if (i % film.fps === 0) process.stdout.write(`\r${i}/${frames} frames`);
    }
    ff.child.stdin.end();
    await ff.done;
    console.log(`\r${file}`);
  }
} finally {
  await browser.close();
}
