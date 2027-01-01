---
name: adco-brand
description: The ADCO (Asia Dance Culture Organization) 2027 brand - guidelines deck, logos, symbols, colors, fonts, poster and reel templates, and a tool that makes new on-brand posters and reel covers. Use for any ADCO or World Dance Festival poster, reel cover, caption, greeting, announcement, event, highlight, update, open call, or brand question.
argument-hint: [what you need, e.g. event poster for 14 May, caption for a recap reel, which red to use]
---

# ADCO brand

The person is a creator, not an engineer. Keep replies short and do the work yourself. Paths are relative to this folder.

1. Read `GUIDELINES.md` first. It is the whole guide in text. `ADCO-brand-guidelines.pdf` is the 47-slide deck: send it when they ask for the deck.
2. No request given? Say what you can make: a poster, a reel cover, a caption, a greeting, or an answer about the rules.

## Make a poster or reel cover
Pick the post type (`announcement`, `event`, `highlight`, `update`, `open-call`), write a spec, then run
`python3 scripts/make_post.py spec.json out.png`. It writes a PNG at double size and an editable SVG. Needs `fonttools` (pip) and Chrome.

```json
{"type": "event", "format": "4x5", "headline": ["WORLD", "DANCE", "FESTIVAL"],
 "korean": ["월드 댄스", "페스티벌"],
 "facts": [["Date", "14 May 2027"], ["Place", "Venue, Seoul"], ["Entry", "Link in profile"]]}
```

- `format`: `4x5` (feed), `a-series` (print layout), `reel` (9:16 cover; facts are left out).
- `headline`: one to three lines, eight words at most. Lines of 5 to 10 letters fill best.
- `peaks`: optional, where the wide letter sits in each line, 0 to 1.
- `photo`: edge to edge. `cutout`: a transparent PNG of an adult dancer, which crosses the last line.
- Look at the PNG yourself before handing it over. Nothing may cover a face or hide a word.

## Always
- Never invent dates, venues, prices, names or credits. Ask, or leave a [bracket]. Facts on the templates are samples.
- Ask whether consent and photo credit are in place. Under 18 needs a guardian's permission, and no cut-outs.
- Never redraw, recolor or stretch the logo. Black or white only.
- Ask for a fluent reader to check Korean and other languages.
- This repository is public. Do not add photos of identifiable people to it without the owner's clear go-ahead.

## Files
`logo/` `symbols/` `icons/` `pattern/` `fonts/` `tokens/` `posters/` `reels/`. In this copy of the deck and templates, photos of people are replaced by placeholders. The version with photos is the "ADCO brand guidelines" artifact in the owner's Claude account.
