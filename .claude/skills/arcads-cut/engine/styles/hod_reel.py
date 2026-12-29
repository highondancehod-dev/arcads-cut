"""/hod-reel: the High on Dance brand reel. Giant Bebas Neue headlines spring in behind the speaker, left-aligned word-by-word
captions pop in on the voice, lime marks the key number and the call to action, and angled violet, lime and black panels wipe
to an end card with the HOD logo."""
from functools import lru_cache
from types import SimpleNamespace

import cv2
import numpy as np

import core as c
import fx
from plan import Plan, norm
from styles.depth_title import warp_card
from styles.kinetic_captions import warp3d

# HOD brand guidelines 2026: monochrome first, lime for one key thing, violet as a small campaign accent
BLACK, WHITE, LIME, VIOLET = (7, 8, 10), (247, 247, 244), (202, 240, 0), (111, 86, 255)
LOGO = c.ENGINE.parent / "brand" / "hod-logo.png"
X0, MAXW, BOTTOM = 80, 850, 1560  # caption block: one left edge, clear of the app's own buttons
HEAD_TOP = 400                    # the top of the head sits at least this low, so headlines have room


def bare(w):
    return w["w"].strip().strip(" .,;:")


def crop(p):
    ys, xs = np.nonzero(p[..., 3].max(1) > 8)[0], np.nonzero(p[..., 3].max(0) > 8)[0]
    return p[ys[0]:ys[-1] + 1, xs[0]:xs[-1] + 1]


def wrap(words, width):
    """Greedy rows of at most `width` characters, also breaking after punctuation."""
    rows, cur = [], []
    for w in words:
        if cur and len(" ".join(bare(x) for x in cur + [w])) > width:
            rows.append(cur)
            cur = []
        cur.append(w)
        if w["w"].strip()[-1:] in ".,!?;:":
            rows.append(cur)
            cur = []
    return rows + ([cur] if cur else [])


class Style:
    """Reads from each plan beat, besides the usual fields:
    text     exactly the spoken words, with capitals and punctuation: the captions are spelled this way
    look     "headline" (label behind the speaker) or "caption" (big words in the captions); default alternates
    big      the spoken words to set big in a caption beat; default: the keyword
    lime     true/false; default: the first number and the last beat
    at       "top" lifts a headline clear above the head; overlap (0..1) is how much of it the head covers
    and "cuts" at the top level of the plan: times where two clips were joined (they get the panel wipe)."""

    bt709 = True  # brand colours must come out exact
    audio_filter = "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000"

    def __init__(self, clip, opts):
        self.clip, self.fps = clip, clip.fps
        words = []
        for w in clip.words:  # the transcriber splits "warm-up" in two
            if w["w"].strip().startswith("-") and words:
                words[-1] = dict(words[-1], w=words[-1]["w"].rstrip() + w["w"].strip(), e=w["e"])
            else:
                words.append(dict(w))
        clip.words = words
        self.plan = Plan(clip, opts)
        self.end = clip.n / clip.fps
        self.tail = int(round(2.25 * clip.fps))  # end-card frames after the clip
        self.cuts = sorted(float(t) for t in (self.plan.cuts or []) if 0 < float(t) < self.end)
        self._snap()
        edges = [0.0, *self.cuts, self.end]
        self.sections = [self._section(a, b) for a, b in zip(edges, edges[1:])]
        self._beats()
        self._captions()
        for s in self.sections:
            s.cam = fx.Cam(s.fr, self._keys(s), drift=3)
        ys = np.arange(c.H, dtype=np.float32)

        def ramp(a, b):
            u = np.clip((ys - a) / (b - a), 0, 1)
            return u * u * (3 - 2 * u)
        self.shade = (.62 * (1 - ramp(0, 620)) + .74 * ramp(1120, 1800))[:, None, None]
        self.logo = cv2.resize(cv2.cvtColor(cv2.imread(str(LOGO)), cv2.COLOR_BGR2RGB), (780, 780),
                               interpolation=cv2.INTER_AREA).astype(np.float32)

    def _snap(self):
        """The first word after a join is often timed early, in the shot before: start it (and its beat) at the cut."""
        for cut in self.cuts:
            for w in self.clip.words:
                if cut - .8 < w["s"] < cut and cut - w["s"] < w["e"] - cut:
                    old, w["s"] = w["s"], cut + .06
                    for b in self.plan.beats:
                        for k in ("t0", "t1", "key_t", "last_t"):
                            if abs(b[k] - old) < .02:
                                b[k] = w["s"]

    # ---------- framing ----------

    def _section(self, a, b):
        """One continuous shot with its own framing, moved down when the head is too close to the top."""
        cl = self.clip
        i0 = int(round(a * self.fps))
        i1 = max(i0 + 1, min(int(round(b * self.fps)), cl.n))
        view = SimpleNamespace(sw=cl.sw, sh=cl.sh, n=cl.n, fps=cl.fps, face=cl.face[i0:i1], plate=cl.plate)
        fr = c.Framing(view, min(1215, cl.sw * 2160 / cl.sh))
        f = view.face
        top = np.percentile((f[:, 1] - f[:, 3] * .95 - fr.y0) * fr.s + fr.ext, 10)
        down = int(c.clamp((HEAD_TOP - top) / fr.s, 0, .09 * cl.sh))
        view.face = cl.face + np.float32([0, down, 0, 0])
        return SimpleNamespace(a=a, b=b, i0=i0, i1=i1, fr=fr, down=down, cam=None)

    def section(self, i):
        return next((s for s in self.sections if i < s.i1), self.sections[-1])

    def _shot(self, i, s, rgb, m):
        """The speaker's own matte (people behind them stay behind the type) and the extended wall."""
        x, y = self.clip.face[min(i, self.clip.n - 1), :2]
        _, lab = cv2.connectedComponents((m > 110).astype(np.uint8))
        me = lab[int(np.clip(y, 0, m.shape[0] - 1)), int(np.clip(x, 0, m.shape[1] - 1))]
        k = self.clip.sh / 1280
        if me:
            keep = cv2.dilate((lab == me).astype(np.float32), np.ones((int(15 * k),) * 2))
            m = (m * cv2.GaussianBlur(keep, (0, 0), 3 * k)).astype(np.uint8)
        if s.down:
            g, d, h = rgb.astype(np.float32), s.down, rgb.shape[0]
            seam = int(60 * k)
            row = cv2.GaussianBlur(g[:max(4, int(10 * k))].mean(0, keepdims=True), (0, 0), 45 * k,
                                   borderType=cv2.BORDER_REPLICATE)
            q = np.linspace(1, 0, seam, dtype=np.float32)[:, None, None]
            g[:seam] = g[:seam] * (1 - q) + row * q
            g = np.concatenate([np.repeat(row, d, 0), g[:h - d]])
            g[:d] += np.random.default_rng(i).normal(0, 1.2, (d, g.shape[1], 1))  # breaks banding
            rgb = c.to_u8(g)
            m = np.concatenate([np.zeros((d, m.shape[1]), np.uint8), m[:h - d]])
        return rgb, m

    # ---------- plan ----------

    def _beats(self):
        beats, look, numbered = self.plan.beats, "caption", False
        self.heads = []
        for k, b in enumerate(beats):
            said = b["text"].split()  # captions take their spelling, capitals and punctuation from the plan
            if [norm(x) for x in said] == [norm(w["w"]) for w in b["words"]]:
                for x, w in zip(said, b["words"]):
                    w["w"] = x
            last = k == len(beats) - 1
            number = any(ch.isdigit() for ch in str(b.get("big") or b["key"]))
            auto = "headline" if last else "caption" if number else "headline" if look == "caption" else "caption"
            look = b["look"] = b.get("look") or auto
            b["lime"] = b.get("lime", last or (number and not numbered))
            numbered |= number
            if look != "headline" or not (b.get("label") or b["key"]):
                continue
            a = max(b["key_t"] - .1, b["t0"] - .05, 0)
            stop = min([t for t in [*self.cuts, self.end] if t > a])
            e = b["last_t"] + 1.9 if not last else self.end + .4
            if not last:
                e = min(e, beats[k + 1]["t0"] + .3)
            e = max(e, a + 1.0)
            if e > stop - .35:
                e = stop + .4  # it stays until the wipe takes it away
            self.heads.append(SimpleNamespace(k=len(self.heads), a=a, e=e, stop=stop, b=b,
                                              text=str(b.get("label") or b["key"]).upper(),
                                              color=LIME if b["lime"] else WHITE, mode=len(self.heads) % 3))
        for h, nx in zip(self.heads, self.heads[1:]):  # never two headlines at once
            if h.e > nx.a and h.stop >= nx.a:
                h.e = max(nx.a, h.a + .5)
        for h in self.heads:
            h.patch = self._head_patch(h)
            h.cy = self._head_y(h)

    def _head_patch(self, h):
        words, lines = h.text.split(), []
        for w in words:
            if lines and len(lines[-1]) + 1 + len(w) <= 12:
                lines[-1] += " " + w
            else:
                lines.append(w)
        h.lines = lines
        ps = [crop(c.text_patch(s, "bebas", min(560, c.fit_size(s, "bebas", 920)), h.color)[0]) for s in lines]
        out = c.layer(sum(p.shape[0] for p in ps) + 22 * (len(ps) - 1), max(p.shape[1] for p in ps))
        y = 0
        for p in ps:
            c.over(out, p, 0, y)
            y += p.shape[0] + 22
        if y - 22 > 440:
            k = 440 / (y - 22)
            out = cv2.resize(out, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
        return out

    def _head_y(self, h):
        """Low enough that the head overlaps the last line, never above the safe area."""
        ph = h.patch.shape[0]
        if h.b.get("at") == "top":
            return ph / 2 + 110
        fr = self.section(int(h.a * self.fps)).fr
        i = range(int((h.a + .2) * self.fps), max(int(min(h.e, h.stop) * self.fps), int((h.a + .2) * self.fps) + 1), 3)
        top = min(fr.face_box(j)[1] - fr.face_box(j)[3] * .95 for j in i)
        last = ph if len(h.lines) == 1 else ph / len(h.lines) * .84
        return max(ph / 2 + 90, top + float(h.b.get("overlap", .28)) * last - ph / 2)

    def _captions(self):
        """Blocks of small rows and big rows, each on screen while it is spoken."""
        blocks = []
        for b in self.plan.beats:
            ws = [w for w in b["words"] if bare(w)]
            big = []
            if b["look"] == "caption":
                want = [norm(x) for x in str(b.get("big") or b["key"]).split()]
                has = [norm(w["w"]) for w in ws]
                j = next((j for j in range(len(has)) if has[j:j + len(want)] == want), None)
                big = list(range(j, j + len(want))) if j is not None and want else \
                    [ws.index(w) for w in b["kw"] if w in ws]
            color = LIME if b["lime"] else WHITE
            if not big:
                blocks += [[("s", r, WHITE)] for r in wrap(ws, 22)]
                continue
            pre, mid, post = ws[:big[0]], ws[big[0]:big[-1] + 1], ws[big[-1] + 1:]
            rows = wrap(pre, 22)
            near = []
            while rows and len(near) < 2 and mid[0]["s"] - rows[-1][0]["s"] < 3:
                near.insert(0, rows.pop())
            blocks += [[("s", r, WHITE)] for r in rows]
            block = [("s", r, WHITE) for r in near] + [("b", r, color) for r in wrap(mid, 9)]
            rest = wrap(post, 22)
            if len(rest) == 1 and len(" ".join(bare(w) for w in post)) <= 12:
                block.append(("s", rest.pop(), WHITE))
            blocks += [block] + [[("s", r, WHITE)] for r in rest]
        self.blocks = []
        for k, rows in enumerate(blocks):
            t0 = rows[0][1][0]["s"] - .06
            end = rows[-1][1][-1]["e"] + .7
            if k + 1 < len(blocks):
                end = min(end, blocks[k + 1][0][1][0]["s"] - .08)
            cut = min(t for t in [*self.cuts, self.end + 9] if t > t0 + .08)
            self.blocks.append(SimpleNamespace(a=t0, e=max(end, t0 + .1), cut=cut, items=self._layout(rows)))

    @staticmethod
    def _layout(rows):
        y, out = BOTTOM, []
        for kind, ws, color in reversed(rows):
            texts = [bare(w).upper() if kind == "b" else bare(w) for w in ws]
            if kind == "b":
                key, wt = "bebas", None
                size = min(300, c.fit_size(" ".join(texts), key, MAXW))
                gap, h = size * .2, size * .70
            else:
                key, wt = "inter", 650
                size = min(84, c.fit_size(" ".join(texts), key, MAXW, wt))
                gap, h = size * .27, size * .74
            x = X0
            for s, w in zip(texts, ws):
                p, base = c.text_patch(s, key, size, color, wt)
                out.append((kind, p, x - 4, y - base, w["s"] - .05))
                x += c.text_w(s, key, size, wt) + gap
            y -= h + (34 if kind == "b" else 30)
        return sorted(out, key=lambda o: o[4])

    def _keys(self, s):
        """A push on every key moment, easing back before the next."""
        keys = [dict(t=s.a, zoom=1.0)]
        if s is self.sections[0]:
            keys = [dict(t=0, zoom=1.12), dict(t=0, zoom=1.0, ease="expo", dur=.6)]
        for b in self.plan.beats:
            if s.a <= b["key_t"] < s.b:
                big = b["look"] == "caption"
                keys.append(dict(t=b["key_t"], zoom=1.10 if big else 1.055, ease="spring",
                                 freq=2.3 if big else 1.8, damp=.5 if big else .6))
                back = max(b["last_t"], b["key_t"]) + 1.1
                if back + .3 < min(b["t1"], s.b):
                    keys.append(dict(t=back, zoom=1.02, ease="smooth", dur=.8))
        return keys

    # ---------- drawing ----------

    def _pose(self, h, t):
        t = max(t, h.a)
        e = fx.spring(t, h.a, 1.7, .58)
        rx = ry = z = 0.0
        cx, cy = c.W / 2, h.cy
        if h.mode == 0:
            z = 1700 * (1 - e)
        elif h.mode == 1:
            ry, cx, z = 65 * (1 - e), cx + 240 * (1 - e), 300 * (1 - e)
        else:
            rx, cy, z = -72 * (1 - e), cy - 140 * (1 - e), 400 * (1 - e)
        q = fx.smooth(t, h.e - .2, .2)
        return dict(cx=cx, cy=cy, rx=rx, ry=ry, z=z + 900 * q, s=1 + .03 * fx.smooth(t, h.a + .2, 1.4),
                    op=c.clamp((t - h.a) / .06) * (1 - q))

    def _headlines(self, dst, t, cam):
        for h in self.heads:
            if not h.a <= t < h.e or t >= h.stop:
                continue
            p, q = self._pose(h, t), self._pose(h, t - .55 / self.fps)
            d = {k: abs(p[k] - q[k]) for k in p}
            n = int(c.clamp(1 + (d["z"] * .3 + d["cx"] + d["cy"] + 6 * d["rx"] + 6 * d["ry"]) / 14, 1, 9))
            for j in range(n):  # sub-frames: real motion blur
                m = {k: q[k] + (p[k] - q[k]) * (j + 1) / n for k in p}
                tmp = c.layer()
                warp_card(tmp, h.patch, m["cx"] + cam["dx"] * .4, m["cy"] + cam["dy"] * .4, m["rx"], m["ry"], 0,
                          m["s"], m["z"])
                dst += tmp * (p["op"] / n)

    def _draw_captions(self, img, t):
        for b in self.blocks:
            if not b.a <= t < min(b.e + .16, b.cut):
                continue
            lay, out = c.layer(), fx.smooth(t, b.e, .16)
            for n, (kind, p, x, y, ts) in enumerate(b.items):
                if t < ts:
                    continue
                h, w = p.shape[:2]
                if kind == "s":
                    e = fx.spring(t, ts, 2.4, .55)
                    r = warp3d(p, rx=-80 * (1 - e), z=240 * (1 - e), shade=.2)
                    if r is None:
                        continue
                    q, ox, oy = r
                    q, pad = fx.blur_patch(q, 0, 66 * (e - fx.spring(t - .6 / self.fps, ts, 2.4, .55)))
                    nx = b.items[n + 1][4] if n + 1 < len(b.items) else 1e9
                    c.over(lay, q, x + w / 2 + ox - pad, y + h / 2 + 66 * (1 - e) + oy - pad,
                           c.clamp((t - ts) / .08) * (1 if t < nx + .12 else .72))
                else:
                    s, sp = (c.lerp(1.8, 1, fx.spring(u, ts, 3., .56)) for u in (t, t - .6 / self.fps))
                    r = warp3d(p, ry=24 * (1 - fx.spring(t, ts, 2.6, .6)), scale=s, shade=0)
                    if r is None:
                        continue
                    q, ox, oy = r
                    tmp = c.layer()
                    c.over(tmp, q, x + w * s / 2 + ox, y + h / 2 + oy, c.clamp((t - ts) / .05))  # from the left edge
                    if abs(sp - s) > .02:
                        tmp = fx.zoom_blur(tmp, x, y + h / 2, min((sp - s) * 1.2, .25), n=7)
                    c.over(lay, tmp)
            if out > 0:
                lay = cv2.warpAffine(lay, np.float32([[1, 0, 0], [0, 1, -70 * out]]), (c.W, c.H))
            soft = cv2.GaussianBlur(cv2.resize(lay[..., 3], (c.W // 4, c.H // 4)), (0, 0), 4)
            img *= (1 - cv2.resize(soft, (c.W, c.H)) / 255 * .45 * (1 - out))[..., None]
            c.over(img, lay, 0, 0, 1 - out)

    @staticmethod
    def _wipe(img, t, t0):
        """Angled panels cross the frame and cover the cut at t0."""
        ys, xs = fx.grid(c.H, c.W)
        u, span = xs + ys * .42, c.W + c.H * .42
        for color, lag, wd in ((VIOLET, 0, .62), (LIME, .045, .16), (BLACK, .06, .55)):
            p = c.clamp((t - (t0 - .24) - lag) / .44)
            lead = p * p * (3 - 2 * p) * span * (1.02 + wd)
            m = (np.clip(lead - u, 0, 1) * np.clip(u - lead + span * wd, 0, 1))[..., None]
            img *= 1 - m
            img += m * np.float32(color)

    def _card(self, t):
        img = np.empty((c.H, c.W, 3), np.float32)
        img[:] = BLACK
        u = t - self.end
        r = img[470:1250, 150:930]  # the supplied logo, untouched, on HOD black with clear space around it
        r[:] = np.maximum(r, self.logo * fx.smooth(u, .12, .3))
        img[:22, :int(c.W * fx.expo(u, .15, .6))] = LIME
        c.put_text(img, "TRAIN  /  CREATE  /  CONNECT", "inter", 36, c.W / 2, 1500, WHITE, 600, .12, "ms",
                   fx.smooth(u, .45, .35))
        return img

    def frame(self, i, rgb, matte):
        """Frames from clip.n on are the end card (rgb and matte are then None)."""
        t = i / self.fps
        if i >= self.clip.n:
            img = self._card(t)
        else:
            s = self.section(i)
            img, a = s.cam.place(i, t, *self._shot(i, s, rgb, matte))
            img = c.grade(img, contrast=1.06)  # light contrast only: skin tones stay natural
            img = img * (1 - self.shade) + np.float32(BLACK) * self.shade
            back = c.layer()
            self._headlines(back, t, s.cam.at(t))
            if back[..., 3].max() > 1:
                am = cv2.resize(cv2.GaussianBlur(cv2.resize(a, (c.W // 4, c.H // 4)), (0, 0), 5), (c.W, c.H))
                back *= (1 - .4 * np.roll(am, 26, 0))[..., None]
                img = c.composite(img, a, back=back)
            self._draw_captions(img, t)
        for t0 in [*self.cuts, self.end]:
            if t0 - .26 < t < t0 + .4:
                self._wipe(img, t, t0)
        return img
