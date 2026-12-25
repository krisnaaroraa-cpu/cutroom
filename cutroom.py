#!/usr/bin/env python3
"""
cutroom - turn a video file into a frame-accurate review page your client can use.

    cutroom cut_v3.mp4

Writes review.html next to the video: a player, a note box that stamps the exact
timecode, and an export button. One file, no account, no upload, no server.

Licence: MIT (c) Raaghav Arora
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from html import escape as escape_html
from urllib.parse import quote

__version__ = "1.0.1"

TEMPLATE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__ - review</title>
<style>
  :root {
    --bg: #0d0f12; --panel: #15181d; --line: #232830; --text: #e8eaed;
    --muted: #9aa3ad; --accent: #ffd166; --danger: #ff6b6b;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0; background: var(--bg); color: var(--text);
    font: 15px/1.5 -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif;
  }
  header {
    display: flex; align-items: baseline; gap: 12px; padding: 14px 18px;
    border-bottom: 1px solid var(--line); flex-wrap: wrap;
  }
  header h1 { font-size: 16px; margin: 0; font-weight: 600; }
  header .meta { color: var(--muted); font-size: 13px; }
  main { display: flex; gap: 18px; padding: 18px; align-items: flex-start; }
  @media (max-width: 900px) { main { flex-direction: column; } }
  .stage { flex: 1 1 62%; min-width: 0; }
  video { width: 100%; background: #000; border-radius: 8px; display: block; }
  .bar { display: flex; gap: 10px; align-items: center; margin-top: 10px; flex-wrap: wrap; }
  .tc {
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 15px;
    background: var(--panel); border: 1px solid var(--line); border-radius: 6px;
    padding: 6px 10px; color: var(--accent);
  }
  button {
    background: var(--panel); color: var(--text); border: 1px solid var(--line);
    border-radius: 6px; padding: 7px 12px; font-size: 14px; cursor: pointer;
  }
  button:hover { border-color: #3a414c; }
  button.primary { background: var(--accent); color: #1a1a1a; border-color: var(--accent); font-weight: 600; }
  .side { flex: 1 1 34%; min-width: 280px; }
  .side h2 { font-size: 13px; text-transform: uppercase; letter-spacing: .08em; color: var(--muted); margin: 0 0 10px; }
  textarea {
    width: 100%; min-height: 74px; resize: vertical; background: var(--panel);
    color: var(--text); border: 1px solid var(--line); border-radius: 6px; padding: 10px;
    font: inherit;
  }
  .compose { display: flex; gap: 8px; align-items: center; margin: 8px 0 18px; }
  .compose .stamp { font-family: ui-monospace, Menlo, monospace; color: var(--accent); font-size: 13px; }
  ol.notes { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 8px; }
  ol.notes li {
    background: var(--panel); border: 1px solid var(--line); border-radius: 8px;
    padding: 10px 12px; display: grid; grid-template-columns: auto 1fr auto; gap: 10px;
    align-items: start;
  }
  ol.notes li .stamp {
    font-family: ui-monospace, Menlo, monospace; font-size: 13px; color: var(--accent);
    cursor: pointer; background: none; border: 0; padding: 0;
  }
  ol.notes li .body { white-space: pre-wrap; word-break: break-word; }
  ol.notes li .del { background: none; border: 0; color: var(--muted); cursor: pointer; font-size: 15px; padding: 0 2px; }
  ol.notes li .del:hover { color: var(--danger); }
  .empty { color: var(--muted); font-size: 14px; }
  footer { padding: 0 18px 26px; color: var(--muted); font-size: 12px; }
  kbd { background: #1e232b; border: 1px solid var(--line); border-radius: 4px; padding: 1px 5px; font-size: 12px; }
</style>
</head>
<body>
<header>
  <h1>__TITLE__</h1>
  <span class="meta">__FPS__ fps &middot; click a timecode to jump &middot; notes stay in this browser</span>
</header>
<main>
  <div class="stage">
    <video id="v" src="__VIDEO__" controls preload="metadata" playsinline></video>
    <div class="bar">
      <span class="tc" id="tc">00:00:00:00</span>
      <button class="primary" id="add">Add note at this frame</button>
      <button id="export">Export CSV</button>
      <button id="copy">Copy all</button>
    </div>
  </div>
  <aside class="side">
    <h2>Notes</h2>
    <textarea id="text" placeholder="What needs fixing at this frame?"></textarea>
    <div class="compose">
      <span class="stamp" id="stamp">00:00:00:00</span>
      <button class="primary" id="save">Save note</button>
    </div>
    <ol class="notes" id="list"></ol>
    <p class="empty" id="empty">No notes yet. Scrub to a frame, type, save.</p>
  </aside>
</main>
<footer>
  <kbd>space</kbd> play/pause &middot; <kbd>&larr;</kbd> <kbd>&rarr;</kbd> step one frame &middot;
  <kbd>n</kbd> new note &middot; <kbd>shift</kbd>+<kbd>&larr;</kbd>/<kbd>&rarr;</kbd> one second
</footer>
<script>
const FPS = __FPS__;
const KEY = __KEY__;
const SEED = __SEED__;
const v = document.getElementById('v');
const tcEl = document.getElementById('tc');
const stampEl = document.getElementById('stamp');
const listEl = document.getElementById('list');
const emptyEl = document.getElementById('empty');
const textEl = document.getElementById('text');

let notes = load();

function pad(n, w) { return String(n).padStart(w || 2, '0'); }
function timecode(sec) {
  sec = Math.max(0, sec || 0);
  const f = Math.round(sec * FPS);
  const ff = f % Math.round(FPS);
  const total = Math.floor(f / Math.round(FPS));
  const s = total % 60, m = Math.floor(total / 60) % 60, h = Math.floor(total / 3600);
  return `${pad(h)}:${pad(m)}:${pad(s)}:${pad(ff)}`;
}
function load() {
  try {
    const raw = localStorage.getItem(KEY);
    if (raw) return JSON.parse(raw);
  } catch (e) {}
  return SEED.slice();
}
function save() { try { localStorage.setItem(KEY, JSON.stringify(notes)); } catch (e) {} }
function render() {
  notes.sort((a, b) => a.t - b.t);
  listEl.innerHTML = '';
  emptyEl.style.display = notes.length ? 'none' : 'block';
  notes.forEach((n, i) => {
    const li = document.createElement('li');
    const b = document.createElement('button');
    b.className = 'stamp';
    b.textContent = timecode(n.t);
    b.onclick = () => { v.currentTime = n.t; v.play(); };
    const body = document.createElement('div');
    body.className = 'body';
    body.textContent = n.text;
    const del = document.createElement('button');
    del.className = 'del';
    del.textContent = 'x';
    del.title = 'delete note';
    del.onclick = () => { notes.splice(i, 1); save(); render(); };
    li.append(b, body, del);
    listEl.appendChild(li);
  });
}
function addNote() {
  const text = textEl.value.trim();
  if (!text) { textEl.focus(); return; }
  notes.push({ t: Math.round(v.currentTime * 1000) / 1000, text });
  textEl.value = '';
  save(); render();
}
function csv() {
  const rows = [['timecode', 'seconds', 'note']];
  notes.forEach(n => rows.push([timecode(n.t), n.t.toFixed(3), '"' + n.text.replace(/"/g, '""') + '"']));
  return rows.map(r => r.join(',')).join('\n');
}
document.getElementById('add').onclick = () => { v.pause(); textEl.focus(); };
document.getElementById('save').onclick = addNote;
document.getElementById('export').onclick = () => {
  const blob = new Blob(['\ufeff' + csv()], { type: 'text/csv' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = 'notes.csv';
  a.click();
  URL.revokeObjectURL(a.href);
};
document.getElementById('copy').onclick = async () => {
  const txt = notes.map(n => `${timecode(n.t)}  ${n.text}`).join('\n');
  try { await navigator.clipboard.writeText(txt); document.getElementById('copy').textContent = 'Copied'; }
  catch (e) { document.getElementById('copy').textContent = 'Copy failed'; }
  setTimeout(() => { document.getElementById('copy').textContent = 'Copy all'; }, 1500);
};
v.addEventListener('timeupdate', () => { tcEl.textContent = timecode(v.currentTime); stampEl.textContent = timecode(v.currentTime); });
v.addEventListener('seeked', () => { tcEl.textContent = timecode(v.currentTime); stampEl.textContent = timecode(v.currentTime); });
document.addEventListener('keydown', (e) => {
  const typing = ['TEXTAREA', 'INPUT'].includes(document.activeElement.tagName);
  if (typing) {
    if (e.key === 'Enter' && (e.metaKey || e.ctrlKey)) { e.preventDefault(); addNote(); }
    return;
  }
  const step = (e.shiftKey ? 1 : 1 / FPS);
  if (e.key === ' ') { e.preventDefault(); v.paused ? v.play() : v.pause(); }
  else if (e.key === 'ArrowLeft') { e.preventDefault(); v.currentTime = Math.max(0, v.currentTime - step); }
  else if (e.key === 'ArrowRight') { e.preventDefault(); v.currentTime = v.currentTime + step; }
  else if (e.key.toLowerCase() === 'n') { e.preventDefault(); v.pause(); textEl.focus(); }
});
render();
</script>
</body>
</html>
"""


def probe_fps(path):
    if shutil.which("ffprobe") is None:
        return 25.0
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0",
                          "-show_entries", "stream=r_frame_rate", "-of", "default=nw=1:nk=1", path],
                         capture_output=True, text=True)
    raw = (out.stdout or "").strip()
    try:
        num, _, den = raw.partition("/")
        fps = float(num) / float(den or 1)
        return round(fps, 3) if fps > 0 else 25.0
    except (ValueError, ZeroDivisionError):
        return 25.0


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="cutroom",
        description="Write a frame-accurate review page next to a video file. "
                    "One HTML file, no account, no upload.")
    ap.add_argument("video", help="the video file to review")
    ap.add_argument("-o", "--out", default="review.html", help="output page (default: review.html)")
    ap.add_argument("--title", help="title shown on the page (default: the file name)")
    ap.add_argument("--fps", type=float, help="frame rate for timecodes (default: read from the file)")
    ap.add_argument("--seed", metavar="JSON",
                    help="a JSON list of {t, text} notes to preload, so a cut can ship with notes")
    ap.add_argument("--version", action="version", version=f"cutroom {__version__}")
    args = ap.parse_args(argv)

    if not os.path.isfile(args.video):
        sys.exit(f"cutroom: no such file: {args.video}")

    fps = args.fps or probe_fps(args.video)
    title = args.title or os.path.splitext(os.path.basename(args.video))[0]
    seed = []
    if args.seed:
        with open(args.seed, "r", encoding="utf-8") as fh:
            seed = json.load(fh)
        if not isinstance(seed, list):
            sys.exit("cutroom: --seed must be a JSON list of {\"t\": seconds, \"text\": \"...\"}")

    video_ref = os.path.relpath(os.path.abspath(args.video), os.path.dirname(os.path.abspath(args.out)) or ".")
    key = "cutroom:" + os.path.basename(args.video)

    html = (TEMPLATE
            .replace("__TITLE__", escape_html(title))
            .replace("__FPS__", json.dumps(fps))
            .replace("__KEY__", json.dumps(key))
            .replace("__SEED__", json.dumps(seed))
            .replace("__VIDEO__", quote(video_ref, safe="/")))

    with open(args.out, "w", encoding="utf-8") as fh:
        fh.write(html)
    print(os.path.abspath(args.out))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
