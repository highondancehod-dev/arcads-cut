# Editor guide: HOD dance reels (for the editor and for Claude)

Goal: for each performance, post the full landscape dance in parts, each under 1 minute, in the All About Style theme.
**Use `render.py` as it is. Do not redesign the template or generate a new look.** No highlight reels are needed.

## Steps for each performance (Claude)

1. Install: `apt-get install -y ffmpeg` if missing, then `pip install -r requirements.txt` (a virtualenv is fine).
2. Put the clip in `footage/`. It must be 16:9 landscape. Anything else: stop and ask.
3. Run `python find_splits.py footage/<clip>.mp4`. Check frames around the candidates and pick splits where the choreography changes. No stretch over 55.5 s.
4. Copy `shows/_template.json` to `shows/<name>.json`. Fill in `video`, `theme_end` and `parts`. A performance under 55.5 s needs one part: remove the `parts` line.
   Set `title` to the batch name in capitals, e.g. "LITTLE STOMPERS"; "11TH ANNUAL STUDENT SHOWCASE" then appears on the line below. If no batch name was given, ask for it.
5. If the clip looks blocky or is below 1080p, run `python render.py shows/<name>.json enhance`. It is slow, so run it in the background. Skip it for clean camera files.
6. Preview: `python render.py shows/<name>.json theme --part 1 --still 3,20` and look at the frames.
7. Render: `python render.py shows/<name>.json theme`. Files land in `out/`.
8. Check before delivering: every part under 60 s, 1080x1920, sound present and in sync, title, part label and both calls to action readable.
9. Make one cover per part (see Covers below).
10. Deliver the MP4s, the covers and one caption per part.

## Brand rules

- HOD logo and show badge: never recolour, stretch, redraw or cover them.
- Colours: black base, fire orange left, ice blue right, cyan for one highlighted word.
- Fonts: Anton for headlines, Montserrat for small text.
- Call to action, always both: Comment "DANCE" and visit highondance.com.
- Show wording: "11th Annual Student Showcase", "All About Style", "High on Dance". (Part of the invitation video wrongly says "27th Edition".)
- Never use AI to redraw, beautify or change the dancers' faces or bodies.

## Captions

Start with the batch name and part, e.g. "LITTLE STOMPERS | Part 1 of 3". Then a hook about that part, one or two warm lines, a pointer to the next or previous part, Comment "DANCE", highondance.com, then 5 hashtags at most.
Always include #HighOnDance, #AllAboutStyle and the batch name, e.g. #LittleStompers. Use only facts HOD has given. Do not name children.

## Privacy

This repository is public. Never commit or upload footage, finished reels or children's names to it (`footage/` and `out/` are ignored by git).

## Covers (thumbnails)

One cover per part, showing the batch name. Use sharp show photos of that batch if there are any, otherwise a still from the video.

    python cover.py out/little-stompers "Little Stompers" footage/photo1.png:.07,.315,.49 footage/photo2.png:.262,.3,.662 footage/photo1.png:.53,.315,.905

The three numbers are the left edge, top edge and right edge of the crop, as fractions of the photo. Check that no face or
child is cut off, the part label covers nobody, and the text is still complete in Instagram's 3:4 profile grid.
