---
description: High on Dance brand reel: giant headlines behind the speaker, word-by-word captions, HOD colours and a logo end card
argument-hint: [video path(s)] [optional notes, e.g. order of clips, silent]
---
Edit the talking-head clip in $ARGUMENTS (or the clip just dropped in the chat) in the **hod-reel** style, using the arcads-cut skill.

Follow the skill's SKILL.md: set it up if this is the first run, analyse the clip, polish plan.json, check the contact sheet, then render with `engine/run.py hod-reel "<clip>" --audio` and tell the user where the video is. **Keep their voice in**, unless they asked for a silent video. A 20-second reel takes several minutes to render, so run it in the background.

**More than one clip:** join them into one file first, in the order they want, trimming silence at the ends. If they gave no order, a "follow" or "save this" line goes last. Put the join times (seconds) in plan.json as `"cuts": [14.0]`: each one gets the angled panel wipe and its own framing.

**Polish plan.json for this style** (the auto plan is only a draft):
- Use about one beat per 1.5 to 2.5 seconds, more than the usual six for clips over 12 seconds.
- `text`: exactly the spoken words, with correct capitals and punctuation. Captions are spelled this way. Fix words the transcriber misheard in `.cache/words.json` too, or the spelling won't match.
- `look`: `"headline"` puts `label` behind the speaker; `"caption"` sets the words in `big` (default: `key`) large in the captions. Mix the two. Headlines are 1 or 2 words, true to what is said.
- `lime`: lime is for the key number and the call to action only. The defaults do this; don't add more.
- `"at": "top"` moves a headline clear of a logo or sign on the wall. `overlap` (0 to 1, default 0.28) sets how much of it the head covers.
- The last beat is the call to action, e.g. label "Follow".

**HOD brand rules:** never edit, recolour or add effects to `brand/hod-logo.png`. No colours beyond black, white, lime and the small violet accent. No heavy filters on people. Voice: confident and encouraging, never hype.

**Voiceover:** if they ask for one in Pranav's voice, follow `brand/voices.md` in the arcads-cut skill.
