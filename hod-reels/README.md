# HOD Annual Day reels: All About Style, 11th Annual Student Showcase

Editors: start with [EDITOR-GUIDE.md](EDITOR-GUIDE.md).

Two reels per performance, 1080x1920, 30 fps, -14 LUFS:

| Reel | What it is |
|---|---|
| `theme` | The landscape performance inside the animated fire/ice invitation theme, split into parts under 1 minute |
| `highlight` | About 30 s, vertical crop, cut on the beat from the best passages |

Both carry the HOD logo and show badge, and end on: Comment "DANCE", visit highondance.com.

## Make reels for the next performance

1. Copy `shows/performance-01.json`, and put the new clip in `footage/` (not committed) and set `video` to that landscape clip (1280x720 or larger, 16:9; 1080p originals give a visibly sharper highlight).
2. `title`: the batch name, shown large with "11TH ANNUAL STUDENT SHOWCASE" below it. Empty shows only the showcase line.
3. `theme_end`: second at which the theme reel moves to the end card (default: 3.8 s before the clip ends). `parts` lists the split seconds, e.g. `[54.25, 109.03]` makes three reels; each gets a 4 s end card, so keep every stretch under 55.5 s and split on a beat. Leave `parts` out for one full reel (max 3 minutes).
4. For the highlight, list `passages`. Each shot is `[start second, x centre 0-1280, zoom]`; `[x1, x2]` as the centre makes a pan. Audio follows the picture.
5. `captions` are `[from, to, white text, cyan text]` in reel seconds; `cta_from` is when the call to action takes over.

```
python render.py shows/<name>.json enhance            # once per clip: clean up + 1080p; used automatically afterwards
python render.py shows/<name>.json both               # out/<name>_part1.mp4 ..., out/<name>_highlight.mp4
python render.py shows/<name>.json theme --part 2     # one part only
python render.py shows/<name>.json theme --still 5,60 # quick preview frames
```

Runs with the arcads-cut virtualenv (`../.claude/skills/arcads-cut/.venv/bin/python`) and ffmpeg.

## Look

Black base; Anton headlines in white with one cyan word; Montserrat wide-tracked small text; fire orange on the left, ice blue on the right.
`assets/hod_logo.png` and `assets/badge.png` come from the HOD Vision Deck. `make_assets.py` cuts `hero.mp4` and `crowd.mp4` from the
invitation and also writes low-res fallback logos, so restore the two PNGs after re-running it.
