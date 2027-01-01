# Brammas Driving School brand guidelines

Brammas has taught Chennai to drive since 1991. The brand should look the way a good instructor sounds: calm, exact and sure of the road.

## Positioning

- **Promise:** you will drive on real roads with confidence, and the paperwork is handled.
- **For:** first-time drivers in R.A. Puram, Mandaveli and Mylapore, women returning to driving, and parents choosing a school for their children.
- **Proof to use:** 35 years, government approved (Regd No. 13/93), two-wheeler and four-wheeler training, licence and RTO support. Keep every number the same as on the website.
- **Look:** premium through restraint. One strong red, clean white, real streets, very few words.

## The idea: everything comes from the road

Every graphic is something a learner meets on a Chennai street. Use these four devices and no others.

1. **The roundel.** The ring and L from the logo. At full size, the empty ring frames the speaker, whose head breaks out of the top.
2. **The milestone.** A kilometre stone with a red cap. It carries numbers and steps: 35 years, step 1, step 2.
3. **The lane.** A dashed line on an ink strip. It shows progress. Dashes turn `lane-yellow` as the learner moves along.
4. **The kerb.** Black and white blocks. They run down both edges of branded scenes. Led by a red band, they wipe between scenes; as square tiles, they flip in and out of the roundel portrait.

## Logo

- Use the full logo with "35 years of driving excellence" when it is at least 400 px wide. Use the compact logo below that, and the roundel below 160 px.
- Show the logo on the first frame of every video. While someone talks, keep the compact logo on its white plate at the top left.
- Keep clear space equal to the width of the L's foot on every side.
- On white or `paper`, use the positive version. On `ink` or dark footage, use the reversed version. The roundel always keeps its white centre.
- Never stretch, recolour, outline or add a shadow to it, and never redraw the lettering.

## Colour

- Aim for about 60 percent footage or white, 25 percent `ink`, 12 percent `brammas-red` and 3 percent `lane-yellow`.
- `brammas-red` is a block with white text on it, or large text on white. Do not set red text on `ink`: it is too dark to read.
- `lane-yellow` marks one thing per frame, on dark only.
- Grade footage natural and neutral. Keep skin tones true; no heavy filters.

## Type

- **Bebas Neue** for headlines and numbers, always in capitals. It is the closest match to the logo lettering.
- **Fira Sans** for everything people read as a sentence. Medium for support lines, Bold for captions.
- **Tamil:** Mukta Malar Bold for captions and Mukta Malar ExtraBold for headlines. Both are free on Google Fonts. Set Tamil about 10 percent smaller than the English beside it.
- Two sizes per frame, no more.

## Pictures and cars

- Every car in a Brammas picture or video carries Brammas branding: the roof sign first, then the tailgate. In-car shots show the logo on the dashboard screen.
- Place the real logo file on the car. Never let an image generator write the name.
- Shoot real Chennai streets in morning or late-afternoon light, with right-hand-drive cars keeping left.
- Show hands, keys, mirrors and roads. Avoid stock smiles, crashed cars and fear.
- Replace generated pictures with photos of your own cars as soon as you have them. Do not present a generated picture as your fleet or a real student.

## Voice

- Speak like the instructor in the next seat: short, warm, specific.
- Say "Learn to drive in R.A. Puram", not "Embark on your driving journey".
- Say "We help with your licence", not "Hassle-free solutions".
- Tamil and English can mix, as people speak in Chennai.
- Never edit a client's words to say more than they said. Never promise a licence or a pass.

## Contact block

Use it at the end of every reel and post, in this order: **+91 94453 46777**, brammasdrivingschool.com, R.A. Puram, Chennai.

## Reel playbook

### Format

- 1080 × 1920, 30 frames a second, 20 to 50 seconds.
- Keep text between 220 px from the top and 1560 px from the top. Instagram covers the rest.
- Keep 72 px clear on the left and 120 px on the right.
- Voice at -14 LUFS. Music sits under it and rises only on the end card.

### Structure

1. **First 1.6 seconds, the brand.** The full logo over a branded car, visible from the very first frame. The camera then dives through the red ring to the speaker.
2. **Next 3 seconds, the hook.** The speaker steps out of a giant roundel, with a two or three word title behind them.
3. **Then, who is speaking.** A small ink tag under the logo, such as "Client review".
4. **The middle.** Change the picture every 3 to 5 seconds: a new framing, a branded car shot, a milestone or the lane explainer.
5. **The payoff.** The roundel portrait again, this time on `brammas-red`, with the strongest line behind the speaker.
6. **Last 5 seconds, the end card.** Branded car, logo, phone number, website, area.

### Arcads-cut effects and when to use them

| Effect | Brammas use |
| --- | --- |
| Cut-out | The roundel portrait: the speaker steps out of the ring. Never use a blurred copy of the footage as a background |
| Infinite zoom | The dive through the red ring after the opening |
| Tile flip | Moving in and out of a roundel portrait |
| Depth title | Hook and payoff, two lines at most |
| 3D card flip | Turning from the speaker to a branded car |
| Liquid glass | One milestone fact, over the chest and never over the face |
| Explainer panel | Steps from learner to licence |
| Kinetic captions | Spoken words, one yellow word per line at most |
| Angled wipe | Rebuilt as the kerb wipe |

Leave out glitch, neon, scrapbook and confetti. They fight the calm.

### Five series to run

- **Client review:** one client, one question, their own words.
- **One-minute lesson:** a single skill, such as a hill start or reverse parking.
- **Chennai roads:** a real junction, and how to handle it.
- **Licence desk:** one RTO question answered per reel.
- **Day one, day ten:** the same learner, twice.

### Before you post

- Captions match what was said.
- The phone number is right.
- The logo is on the first frame, and on screen in every scene after it.
- Every car shows the logo.
- The client has agreed to be posted.

## Files in this folder

- `contact.json`: phone, website, area and call to action. Change them here and every new reel's end card follows.
- `tokens.json`: exact colours, type styles, spacing and corner sizes.
- `logos/`: full, compact and single-colour logos, and the roundel. The lettering is enlarged from a 350 × 100 px original, so use the original artwork for print and signs.
- `overlays/`: transparent pieces for a 1080 × 1920 video, including the kerb wipe (`kerb-wipe-transition.mov`) and the contact block.
- `pictures/`: street, wheel, keys and road. They are generated pictures with the real logo placed on them: backgrounds only, never shown as the school's own fleet or students.

The `/brammas-reel` command applies all of this to a clip.
