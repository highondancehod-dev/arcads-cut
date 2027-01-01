---
description: Brammas Driving School brand reel: logo opening, roundel cut-out, English and Tamil kinetic captions, animated road, contact end card
argument-hint: [video path(s)] [optional notes, e.g. client review, key points, silent]
---
Edit the talking-head clip in $ARGUMENTS (or the clip just dropped in the chat) in the **brammas-reel** style, using the arcads-cut skill. If there is no clip and they only want the brand (a post, a caption, a poster, a question), read `brand/brammas/GUIDELINES.md` in the skill and follow it.

Read `brand/brammas/GUIDELINES.md` first. Then follow the skill's SKILL.md: set it up if this is the first run, analyse the clip, polish plan.json, check the contact sheet, render with `engine/run.py brammas-reel "<clip>" --audio` and tell the user where the video is. **Keep the voice in**, unless they asked for a silent video. It takes several minutes, so run it in the background.

**Before analysing:** if the clip has long pauses, trim them with ffmpeg first. Put the join times (seconds, on the trimmed clip) in plan.json as `"cuts": [5.2, 11.6]`: each lands on a new framing, like a second camera.

**Polish plan.json for this style** (the auto plan is only a draft). Use one beat per 2 to 4 seconds, at their real times, and give each a `scene`:

| `scene` | What it shows | It reads |
|---|---|---|
| `hook` | Speaker steps out of the white roundel, title behind them. First beat | `label`, 2 or 3 words |
| `talk` | Speaker full frame with a caption | `caption` |
| `photo` | Branded car picture with a caption | `photo`: `wheel`, `keys`, `street` or `road`; `caption` |
| `card` | The shot flips over to a branded car | `label` ("Real roads\|Real practice"), `sub` |
| `roads` | A Brammas car drives an animated road, speaker in a small roundel. 4 to 6 seconds | `label`, up to 3 `signs` |
| `strike` | White roundel, a worry gets crossed out | `label` ("Driving fear"), `sub` ("gone!") |
| `steps` | Split screen, milestones land on a road | `label`, `sub`, up to 3 `steps` of two words |
| `close` | Red roundel with the strongest line. Last beat | `caption` |

- `caption` is one to three rows. The row in stars is the big one: `["my trainer was", "*so patient*", "with me"]`. Use the speaker's exact words, in the language they spoke; Tamil and English can mix. Key points only, not every word.
- `signs`: `{"word": "traffic", "label": "Traffic", "icon": "traffic"}`. `word` is the spoken word it lands on. Icons: `bend`, `signal`, `traffic`, `narrow`.
- Words land when they are said. If one misses, fix its spelling in `.cache/words.json`, or give the beat `times`, one second value per caption word.
- `"tag": "Client review"` at the top level puts a small label under the logo. Use it only for real clients.
- **Tamil:** run `bash scripts/brammas_fonts.sh` once for Mukta Malar. If it prints `NEED_TAMIL_SHAPING`, install FriBiDi. Transcribers often mishear Tamil and names, so show the user the captions before the final render.

**Music:** `PY engine/brammas_sound.py "<rendered mp4>" "<clip folder>/<clip name>_arcads-cut/.cache"` adds an original music bed, whooshes and hits under the voice. Do this unless they want voice only.

**Brand rules:**
- The name is always spelled Brammas, as in the logo. Transcripts get it wrong; fix it.
- Never redraw, recolour or stretch the logo. Every car shown carries it.
- Yellow only for the key words on dark footage. No red text on black. No blurred copy of the footage as a background.
- Never put words in a client's mouth, and never promise a licence or a pass.
- The phone number, website and area come from `brand/brammas/contact.json`. Change them there.
