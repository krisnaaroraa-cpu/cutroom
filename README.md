# cutroom

![a clip on its own, then the same clip as a review page with a note stamped to a frame](assets/before-after.gif)

**Turn any video into a frame-accurate review page your client can actually use.**

One HTML file. No account, no upload, no Frame.io, no monthly fee.

```bash
cutroom cut_v3.mp4
# -> review.html, sitting next to your video
```

[Try the live demo](https://krisnaaroraa-cpu.github.io/cutroom/) - a 10 second clip with three sample notes already in it.

Send the page and the video to your client. They open the file, scrub, type notes stamped to the exact frame, and send you the CSV back.

## Why

Sending a cut usually means uploading a client's footage to someone else's server, or paying per seat for a review tool. If you just need notes on frames, none of that is necessary: a browser can play a video and remember notes on its own.

## What you get

- **Frame-accurate timecodes** - `00:01:04:12`, using the clip's real frame rate
- **Notes stamped to the frame** - add one at the playhead, or hit `N` and type
- **Click a timecode to jump** - review is a list you can move through
- **Export CSV** - timecode, seconds, note, ready to paste into a spreadsheet or a client email
- **Copy all** - plain text notes, straight into a message
- **Frame stepping** - arrow keys step one frame, shift+arrow one second
- **Works offline** - `file://` in any browser, no server, no build step
- **Ship it with notes** - `--seed notes.json` preloads your own notes so the first review round is already in the page

![cutroom: a video on the left, notes stamped to frames on the right](assets/screenshot.png)

## Install

Needs Python 3.8+. No other dependency: it writes the HTML itself.

```bash
pipx install git+https://github.com/krisnaaroraa-cpu/cutroom.git
```

Or run it from the repo:

```bash
git clone https://github.com/krisnaaroraa-cpu/cutroom.git
python3 cutroom/cutroom.py cut_v3.mp4
```

## Use

```bash
# the basic case: review.html next to the video
cutroom cut_v3.mp4

# name the page and the title the client sees
cutroom cut_v3.mp4 -o "acme-spot-v3-review.html" --title "Acme spot - v3"

# force a frame rate if the file reports a variable one
cutroom cut_v3.mp4 --fps 23.976

# send a cut with your own notes already on it
cutroom cut_v3.mp4 --seed my-notes.json
```

`my-notes.json` is a list:

```json
[
  {"t": 4.2, "text": "Music dips here. Lift the bed 2 dB under the VO."},
  {"t": 7.8, "text": "Can we end on the wide instead?"}
]
```

Then put `review.html` and the video in the same folder, zip them, and send it.

## A worked example, start to finish

The repo ships a 10 second clip and three seed notes, so this runs as written.

```bash
git clone https://github.com/krisnaaroraa-cpu/cutroom.git
cd cutroom
python3 cutroom.py docs/demo.mp4 -o review.html --title "Big Buck Bunny - cut v3" --seed seed.json
# /home/you/cutroom/review.html
```

Open `review.html`. The clip plays on the left, and the three seeded notes sit on the right at 00:00:01:12, 00:00:04:06 and 00:00:07:24. Scrub to 00:00:02:12, add a note, and the list gains:

```
00:00:02:12   Trim the logo beat, it drags
```

Press Export CSV and this is the file that lands in the downloads folder:

```csv
timecode,seconds,note
00:00:01:12,1.400,"Hold this opening 6 frames longer - it cuts before the title lands."
00:00:02:12,2.400,"Trim the logo beat, it drags"
00:00:04:06,4.200,"Music dips here. Lift the bed 2 dB under the VO."
00:00:07:24,7.800,"Can we end on the wide instead of the close? Everything else is approved."
```

That is the whole round trip: a video file in, one HTML page out, a CSV of frame-stamped notes back.

## Keys

| Key | Does |
| --- | --- |
| `space` | play / pause |
| `←` `→` | step one frame |
| `shift` + `←` `→` | step one second |
| `n` | jump to the note box |

## What it does not do

- **It does not host anything.** The page runs from a local file. If you want a link, put the page and video on any static host yourself; there is no server behind this.
- **It does not sync notes between people.** Notes live in the viewer's browser storage until they hit Export. Two clients reviewing separately have two sets of notes; you get both CSVs.
- **It does not store notes on your machine.** Clear the browser data and they are gone, so export before closing.
- **It does not draw on frames** (no arrows, circles or scribbles), and there are no versions or approvals.
- **It is not secure.** Anyone with the file can open it and read the notes already seeded in it. Do not seed anything confidential.
- **Seeking is browser seeking.** Timecodes are frame-accurate in display and in the note stamp, but a browser can land on the nearest keyframe, especially in long H.264 files with sparse keyframes.
- **It does not transcode.** The browser has to be able to play the file: H.264/AAC in MP4 works everywhere, ProRes and some HEVC do not.

## Made by

Raaghav Arora, video editor and 3D artist in Kanpur, India.
Portfolio: [krisnaaroraa-cpu.github.io](https://krisnaaroraa-cpu.github.io/) - GitHub: [krisnaaroraa-cpu](https://github.com/krisnaaroraa-cpu).

Demo footage: Big Buck Bunny, (c) Blender Foundation, CC BY 3.0.

MIT licence.
