"""/brammas-reel: the Brammas Driving School brand reel. Opens on the logo over a branded car, then the speaker steps out of a giant
roundel; kinetic captions in English and Tamil, an animated drive, branded car shots, milestone steps, kerb wipes, contact end card."""
import json
import math
import sys
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from PIL import features

import core as c
import fx
from brammas_roads import Roads
from plan import Plan
from styles.depth_title import warp_card
from styles.kinetic_captions import chroma_rgba, warp3d

# Brammas brand colours (brand/brammas/tokens.json)
RED, INK, WHITE, YEL, GREY = (182, 30, 34), (19, 22, 22), (255, 255, 255), (245, 184, 28), (217, 220, 219)
PAPER = (244, 245, 244)
B = c.ENGINE.parent / "brand" / "brammas"
W, H = c.W, c.H
INTRO, END = 1.6, 5.6          # seconds: branded opening before the clip, contact card after it
RI, CY = 412, 1110             # the roundel portrait: inner radius and centre height
FACE_W, FACE_Y = 430, 980         # how large and how high the face sits in the roundel portrait
DARK = ("talk", "photo")       # scenes on footage: white captions, lane-yellow key words

c.FONTS.update({"fira-m": ("FiraSans-Medium.ttf", False), "fira-sb": ("FiraSans-SemiBold.ttf", False),
                "fira-b": ("FiraSans-Bold.ttf", False)})
# Tamil: Mukta Malar is the brand face (scripts/brammas_fonts.sh fetches it); a system Tamil font is the stand-in
TAMIL = ["MuktaMalar-Bold.ttf", "/usr/share/fonts/truetype/noto/NotoSansTamil-Bold.ttf",
         "/System/Library/Fonts/Supplemental/Tamil Sangam MN.ttc", "C:/Windows/Fonts/NirmalaB.ttf",
         "/usr/share/fonts/truetype/freefont/FreeSans.ttf"]


def tamil_font():
    for f in TAMIL:
        if (c.FONT_DIR / f).exists():
            return f
    return None


THICKEN = 0


def is_tamil(s):
    return any(0x0B80 <= ord(ch) <= 0x0BFF for ch in s)


def simp(s):
    return "".join(ch for ch in s.lower() if ch not in " .,;:!?'\"*-\u2019\u201c\u201d")


def png(n, w=None):
    p = cv2.cvtColor(cv2.imread(str(B / n), cv2.IMREAD_UNCHANGED), cv2.COLOR_BGRA2RGBA).astype(np.float32)
    p[..., :3] *= p[..., 3:] / 255
    return p if w is None else cv2.resize(p, (w, round(p.shape[0] * w / p.shape[1])), interpolation=cv2.INTER_AREA)


def photo(n):
    return cv2.cvtColor(cv2.imread(str(B / n)), cv2.COLOR_BGR2RGB).astype(np.float32)


def trim(p):
    ys, xs = np.nonzero(p[..., 3].max(1) > 8)[0], np.nonzero(p[..., 3].max(0) > 8)[0]
    return p[ys[0]:ys[-1] + 1, xs[0]:xs[-1] + 1]


@lru_cache(256)
def tx(s, key="bebas", size=100, color=WHITE):
    return trim(c.text_patch(s, key, size, color)[0])


def runs(w):
    """Split a word into Tamil and Latin runs, so each gets its own typeface."""
    out = []
    for ch in w:
        k = 0x0B80 <= ord(ch) <= 0x0BFF
        if out and out[-1][0] == k:
            out[-1][1] += ch
        else:
            out.append([k, ch])
    return out


@lru_cache(512)
def mix(w, key, size, color):
    """One word in brand type: Bebas Neue / Fira Sans for English, a matching heavy Tamil. Returns (patch, baseline)."""
    ps = []
    for ta, s in runs(w):
        if ta:
            z = int(size * (.74 if key else .92))
            ps.append(c.text_patch(s, "tamil", z, color, stroke=max(1, round(z * THICKEN)) if THICKEN else 0, stroke_color=color))
        else:
            ps.append(c.text_patch(s, "bebas" if key else "fira-b", int(size), color))
    base = max(b for _, b in ps)
    h = base + max(p.shape[0] - b for p, b in ps)
    out = c.layer(h, sum(p.shape[1] for p, _ in ps))
    x = 0
    for p, b in ps:
        c.over(out, p, x, base - b)
        x += p.shape[1]
    xs = np.nonzero(out[..., 3].max(0) > 8)[0]
    return out[:, xs[0]:xs[-1] + 1], base


def fit(row, key, z, width):
    while z > 20 and sum(mix(w[0], key, z, WHITE)[0].shape[1] for w in row) + z * .24 * (len(row) - 1) > width:
        z -= 4
    return z


def stone(w, h, cap=.34):
    """The milestone: a rounded-top kilometre stone, red cap over white."""
    r = w // 2
    ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
    top = np.clip(r - np.hypot(xs - w / 2 + .5, (ys - r) * 1.0), 0, 1)
    m = np.where(ys < r, top, 1.0).astype(np.float32)
    p = c.fill(m, WHITE)
    y = int(h * cap)
    p[:y] = c.fill(m[:y], RED)
    return p


def lanes(w, h, dash=60, gap=44, color=WHITE, off=0.0):
    ys = (np.arange(h) + off) % (dash + gap)
    return c.fill(np.repeat((ys < dash).astype(np.float32)[:, None], w, 1), color)


class Style:
    """Reads from each plan beat, besides the usual fields:
    scene    hook, talk, photo, card, roads, strike, steps or close (default: hook first, close last, talk and photo between)
    caption  rows of text; a row in *stars* is the big key line: ["my coach was", "*so patient*"]. Spoken words land on the voice
    label    the scene's title; sub its second line; photo: wheel, keys, street or road
    signs    roads only, up to 3: {"word": "traffic", "label": "Traffic", "icon": "bend" | "signal" | "traffic" | "narrow"}
    steps    steps only, up to 3 short lines, each landing when it is said
    times    optional: exact seconds for the caption words, when the voice match is wrong
    and at the top level: "tag" (small label under the logo) and "cuts" (times where pauses or clips were joined)."""

    bt709 = True  # brand colours must come out exact
    audio_filter = f"adelay={int(INTRO * 1000)}:all=1,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000"

    def __init__(self, clip, opts):
        self.clip, self.fps = clip, clip.fps
        self.lead, self.tail = int(INTRO * self.fps), int(END * self.fps)
        self.end = clip.n / self.fps
        self.plan = Plan(clip, opts)
        self.contact = json.loads((B / "contact.json").read_text(encoding="utf-8"))
        self.tag = opts.get("tag") or self.plan.d.get("tag", "")
        self.hits, self.whooshes = [], [-INTRO + .15, 0.0]
        self._tamil()
        self._scenes()
        self.sharp = .55 if clip.sw < 900 else .2            # small clips get a light sharpen after enlarging

        vertical = clip.sw / clip.sh < .7
        self.fr = c.Framing(clip, 1215)
        probe = c.Framing(clip, 1530, ext_dark=.75)
        fw = float(np.median(clip.face[:, 2])) * probe.s
        crop = c.clamp(1530 * fw / FACE_W, 1000, 1590 if vertical else 2600)
        self.wide = c.Framing(clip, crop, ext_dark=.75)
        fb = np.median([self.wide.face_box(i) for i in range(0, clip.n, 10)], 0)
        self.oy = int(c.clamp(FACE_Y - fb[1], CY + RI + 12 - H, 500))
        lo, hi = W / 2 + RI + 6 - self.wide.mx - self.wide.pw, W / 2 - RI - 6 - self.wide.mx
        self.ox = int(c.clamp(W / 2 - fb[0], lo, hi)) if lo < hi else 0
        self.cam = fx.Cam(self.fr, self._keys(), drift=3)
        k = [dict(t=0, zoom=1.0)]
        for g in self.groups:
            if g["kind"] in ("hook", "strike", "close", "steps"):
                k += [dict(t=g["t0"], zoom=1.0, ease="cut"), dict(t=g["t0"] + .05, zoom=1.035, ease="smooth", dur=max(1, g["t1"] - g["t0"]))]
        self.wcam = fx.Cam(self.wide, k, drift=3)

        self.im = {k: photo(f"pictures/{k}.jpg") for k in ("street", "wheel", "keys", "road")}
        self.logo, self.pos = png("logos/logo-compact-reversed.png", 760), png("logos/logo-compact-positive.png", 640)
        self.full = png("logos/logo-full-positive.png", 820)
        ys = np.arange(H, dtype=np.float32)
        r = lambda a, b: (lambda u: u * u * (3 - 2 * u))(np.clip((ys - a) / (b - a), 0, 1))
        self.low = (.66 * r(1050, 1750))[:, None, None]
        self.top = (.5 * (1 - r(0, 480)))[:, None, None]
        self.plate = self._plate()
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        d = np.hypot(xx - W / 2, yy - CY)
        self.disc = np.clip(RI - d + .5, 0, 1)[..., None]
        self.ring = (np.clip(RI + 34 - d + .5, 0, 1) * np.clip(d - RI + 1.5, 0, 1))[..., None]
        pop = np.clip((CY - 60 - yy) / 60, 0, 1) * np.clip((370 - np.abs(xx - W / 2)) / 40, 0, 1)
        self.region = np.maximum(self.disc[..., 0], pop)
        self.dist = d
        for g in self.groups:
            if g["kind"] == "roads":
                g["roads"] = Roads(g["t0"], g["t1"] + .4, self.pos, tx, g["signs"])
            if g["kind"] == "card":
                g["back"] = self._back(g["beats"][0])
        self.first = (clip.frame_at(0), clip.matte(0))
        json.dump({"lead": INTRO, "end": self.end, "tail": END, "whoosh": sorted(self.whooshes), "hit": sorted(self.hits)},
                  open(clip.cache / "brammas_sound.json", "w"))

    def _tamil(self):
        text = json.dumps(self.plan.d, ensure_ascii=False)
        if not is_tamil(text):
            return
        f = tamil_font()
        if not f:
            sys.exit("NEED_TAMIL_FONT: run bash scripts/brammas_fonts.sh, then render again")
        if not features.check("raqm"):
            sys.exit("NEED_TAMIL_SHAPING: Tamil letters would come out in the wrong order. Install FriBiDi (Mac: brew install fribidi), then run again")
        if "Mukta" not in f:
            print(f"note: using {Path(f).name} for Tamil; run scripts/brammas_fonts.sh for the brand font Mukta Malar", flush=True)
        c.FONTS["tamil"] = (f, False)
        global THICKEN
        THICKEN = .021 if "FreeSans" in f else 0

    # ---------- the plan, as scenes ----------
    def _scenes(self):
        beats = self.plan.beats
        pics, n = ["wheel", "keys", "street"], 0
        for k, b in enumerate(beats):
            if not b.get("scene"):
                if k == 0:
                    b["scene"] = "hook"
                elif k == len(beats) - 1:
                    b["scene"] = "close"
                else:
                    b["scene"] = "photo" if k % 2 == 0 and b["t1"] - b["t0"] >= 1.9 else "talk"   # short lines stay on the speaker
            if b["scene"] == "photo" and not b.get("photo"):
                b["photo"] = pics[n % 3]
                n += 1
        self.groups = []
        for b in beats:                                      # neighbours in the same kind of shot play as one scene
            g = self.groups[-1] if self.groups else None
            if g and b["scene"] == g["kind"] in DARK and b.get("photo") == g["photo"]:
                g["beats"].append(b)
                g["t1"] = b["t1"]
            else:
                self.groups.append({"kind": b["scene"], "photo": b.get("photo"), "t0": b["t0"], "t1": b["t1"], "beats": [b]})
        self.groups[0]["t0"] = 0.0
        self.groups[-1]["t1"] = self.end + 1
        self.trans = []                                      # (time, which transition)
        for p, g in zip(self.groups, self.groups[1:]):
            if g["kind"] in ("strike", "close", "hook") or p["kind"] == "hook" or g["kind"] == "talk":
                self.trans.append((g["t0"], "tiles"))
            elif g["kind"] != "card" or p["kind"] != "talk":
                self.trans.append((g["t0"], "kerb"))
        self.trans.append((self.end, "kerb"))
        self.whooshes += [t for t, _ in self.trans]
        for g in self.groups:
            for k, b in enumerate(g["beats"]):
                light = g["kind"] in ("strike",)
                key = YEL if g["kind"] in DARK else WHITE
                b["rows"] = []
                if g["kind"] in ("talk", "photo", "close"):
                    b["rows"] = self._rows(b, b.get("caption") or self._auto_caption(b), WHITE, key)
                elif light:
                    b["rows"] = self._rows(b, [f"*{b['label']}*"] + ([f"*{b['sub']}*"] if b.get("sub") else []), INK, INK)
                    if len(b["rows"]) > 1:
                        b["rows"][1] = [(w, q, RED, t) for w, q, _, t in b["rows"][1]]
                b["out"] = b["t1"] - .3 if k < len(g["beats"]) - 1 else 1e9
                self.hits += [r[0][3] for r in b["rows"] if r[0][1]]
            b = g["beats"][0]
            if g["kind"] == "roads":
                g["title"] = self._rows(b, self._two(b["label"]), RED, RED)
                g["signs"] = [(s.get("icon", "bend"), s["label"], self._when(b, s.get("word", s["label"]), g["t0"] + 1 + k))
                              for k, s in enumerate(b.get("signs", [])[:3])]
                self.hits += [r[0][3] for r in g["title"]]
            if g["kind"] == "steps":
                g["steps"] = [(s, self._when(b, s, g["t0"] + .9 + 1.2 * k)) for k, s in enumerate(b.get("steps", [])[:3])]
                self.hits += [t for _, t in g["steps"]]
            if g["kind"] == "card":
                self.whooshes.append(g["t0"] + .9)

    @staticmethod
    def _two(label):
        """A title as at most two lines: split at "|", else before the last word."""
        p = [x.strip() for x in label.split("|")] if "|" in label else label.rsplit(" ", 1)
        return [x for x in p if x][:2]

    def _when(self, b, text, default):
        """When the first word of text that the speaker really says in this beat starts."""
        for w in text.split():
            for s in b["words"]:
                if len(simp(w)) > 2 and simp(s["w"]).startswith(simp(w)[:5]):
                    return s["s"]
        return default

    @staticmethod
    def _auto_caption(b):
        ws, kw = b["words"], b["kw"]
        if not ws or not kw:
            return [f"*{b['label']}*"]
        i, j = ws.index(kw[0]), ws.index(kw[-1])
        rows = [" ".join(w["w"] for w in ws[max(0, i - 3):i]), "*" + " ".join(w["w"] for w in ws[i:j + 1]).strip(" .,;:") + "*",
                " ".join(w["w"] for w in ws[j + 1:j + 4])]
        return [r.strip() for r in rows if r.strip(" *")]

    def _rows(self, b, rows, col, keycol):
        """Caption rows as [(word, is_key, colour, time)]: each word lands when it is said, or just after the one before."""
        said, at, last, out = b["words"], 0, b["t0"] - .1, []
        times = list(b.get("times", []))
        for row in rows:
            key = row.startswith("*") and row.endswith("*")
            r = []
            for w in row.strip("*").split():
                t = None
                if times:
                    t = float(times.pop(0))
                else:
                    for j in range(at, len(said)):
                        x, y = simp(w), simp(said[j]["w"])
                        if x and y and (x == y or (len(x) > 3 and len(y) > 3 and (x.startswith(y) or y.startswith(x)))):
                            t, at = said[j]["s"], j + 1
                            break
                t = last + .16 if t is None else max(t, last + .06)
                last = t
                latin = w.upper() if key else w
                r.append((latin, int(key), keycol if key else col, t))
            if r:
                out.append(r)
        return out

    # ---------- camera ----------
    def _keys(self):
        k, z = [dict(t=0, zoom=1.0)], [1.0, 1.09, 1.02, 1.11, 1.0, 1.08]
        cuts = self.plan.d.get("cuts") or []
        for j, t in enumerate(cuts):                         # a joined pause lands on a new framing, like a second camera
            k += [dict(t=t, zoom=z[j % 6], ease="cut"), dict(t=t + .05, zoom=z[j % 6] + .035, ease="smooth", dur=2.6)]
        if not cuts:
            for j, b in enumerate(self.plan.beats):
                k.append(dict(t=b["t0"], zoom=z[j % 6], ease="smooth", dur=1.2))
        return k

    # ---------- kinetic captions (the /kinetic-captions moves in Brammas type and colour) ----------
    @staticmethod
    def _layout(rows, cy, big, small, width, lead):
        laid, boxes, y = [], [], 0
        for row in rows:
            key = any(w[1] for w in row)
            size = fit(row, key, big if key else small, width)
            ta = key and all(k for w in row for k, x in runs(w[0]) if x.strip(" -!?.,"))
            h = size * (.60 if ta else .70) if key else size * .74
            ps = [mix(w[0], key, size, w[2]) for w in row]
            gap = size * .24
            x0 = x = W / 2 - (sum(p.shape[1] for p, _ in ps) + gap * (len(ps) - 1)) / 2
            for (w, k, col, ts), (pt, base) in zip(row, ps):
                laid.append([pt, x + pt.shape[1] / 2, y + h - base + pt.shape[0] / 2, key, ts - .05])
                x += pt.shape[1] + gap
            boxes.append([x0, y, x - gap, y + h])
            y += h + lead + (22 if key and any(k for w in row for k, _ in runs(w[0])) else 0)
        off = cy - (boxes[-1][3] if boxes else 0) / 2
        for q in laid:
            q[2] += off
        return laid, [(a, b + off, d, e + off) for a, b, d, e in boxes]

    def _kin(self, img, t, rows, cy, t1=99, big=226, shade=True, width=880, lead=40, small=86):
        """Small words tip up out of depth; key words slam in with zoom blur and a chromatic hit; the lockup flies up at t1."""
        if not rows or not rows[0][0][3] - .05 <= t < t1 + .4:
            return None
        laid, boxes = self._layout(rows, cy, big, small, width, lead)
        lay = c.layer()
        for pt, x, yy, k, ts in laid:
            if t < ts:
                continue
            if k:
                sc = lambda u: c.lerp(1.9, 1, fx.spring(u, ts, 3.1, .52))
                a, b = sc(t), sc(t - .6 / self.fps)
                q = warp3d(pt, ry=30 * (1 - fx.spring(t, ts, 2.6, .55)), scale=a, shade=.3)
                K = c.layer() if t - ts < .4 else lay
                if q:
                    c.over(K, q[0], x + q[1], yy + q[2], c.clamp((t - ts) / .05))
                if K is not lay:
                    if abs(b - a) > .012:
                        K = fx.zoom_blur(K, x, yy, min((b - a) * 1.4, .35), n=7)
                    c.over(lay, chroma_rgba(K, 20 * math.exp(-(t - ts) / .11)))
            else:
                e, ep = fx.spring(t, ts, 2.4, .52), fx.spring(t - .6 / self.fps, ts, 2.4, .52)
                q = warp3d(pt, rx=-82 * (1 - e), z=260 * (1 - e))
                if q:
                    g, pad = fx.blur_patch(q[0], 0, 74 * (ep - e))
                    c.over(lay, g, x + q[1] - pad, yy + 74 * (1 - e) + q[2] - pad, c.clamp((t - ts) / .09))
        o = fx.expo(t, t1, .4) if t > t1 else 0
        if o > 0:
            M = np.float32([[1 - .1 * o, 0, W / 2 * .1 * o], [0, 1 - .35 * o, cy * .35 * o - 260 * o]])
            lay = cv2.warpAffine(lay, M, (W, H))
        sh = cv2.GaussianBlur(cv2.resize(lay[..., 3], (W // 4, H // 4)), (0, 0), 9) * shade
        img *= (1 - np.minimum(cv2.resize(sh, (W, H)) / 255 * 1.0, .58) * (1 - o))[..., None]
        c.over(img, lay, 0, 0, 1 - o)
        return boxes

    # ---------- pieces ----------
    def _title(self, dst, lines, t, t0, t1, cy, cam, gap=18):
        """Depth title: lines spring out of depth behind the speaker."""
        tot = sum(p.shape[0] for p in lines) + gap * (len(lines) - 1)
        y = cy - tot / 2
        for k, p in enumerate(lines):
            a = t0 + .16 * k
            yy = y + p.shape[0] / 2
            y += p.shape[0] + gap
            if t < a:
                continue
            q = fx.smooth(t, t1 - .22, .22)
            for j in range(5):
                u = max(a, t - .55 / self.fps * (4 - j) / 4)
                e = fx.spring(u, a, 1.7, .6)
                warp_card(dst, p, W / 2 + cam["dx"] * .4 + (-1) ** k * 160 * (1 - e), yy + cam["dy"] * .4, 0, (-1) ** k * 60 * (1 - e), 0,
                          1 + .03 * fx.smooth(t, a + .3, 2), 1300 * (1 - e) + 900 * q, (c.clamp((u - a) / .08) * (1 - q)) * (1 if j == 4 else .22))

    def _shot(self, i, t, wide=False):
        g = self.clip_frame
        cam = self.wcam if wide else self.cam
        img, a = cam.place(i, t, *g)
        soft = cv2.GaussianBlur(img, (0, 0), 2.2)
        img = img + (img - soft) * self.sharp
        img = c.grade(img, contrast=1.05, sat=1.03, warm=.004, gamma=1.03)
        return img * (1 - self.low * .55) * (1 - self.top * .5), a, cam.at(t)

    def _back(self, b):
        """Back of the flipped card: the branded car, with the beat's label."""
        w, h = 810, 1440
        p = np.empty((h, w, 4), np.float32)
        p[..., 3] = 255
        p[..., :3] = cv2.resize(self.im[b.get("photo") or "street"], (w, h), interpolation=cv2.INTER_AREA)
        g = np.clip((np.arange(h) - 780) / 560, 0, 1)[:, None, None] ** .8 * .82
        p[..., :3] = p[..., :3] * (1 - g) + np.float32(INK) * g
        for s, y in zip(self._two(b["label"]), (1010, 1190)):
            row = [(s.upper(), 1, WHITE, 0)]
            q, _ = mix(s.upper(), 1, fit(row, 1, 190, 700), WHITE)
            c.over(p, trim(q), 56, y)
        if b.get("sub"):
            c.over(p, trim(mix(b["sub"], 0, fit([(b["sub"], 0, WHITE, 0)], 0, 42, 700), GREY)[0]), 58, 1362)
        return p * c.rrect(w, h, 46)[..., None]

    def _card(self, i, t, g):
        """3D card flip: the live shot becomes a card, then turns to show the branded car."""
        a = g["t0"]
        k = fx.smooth(t, a, .7)
        img, _, _ = self._shot(i, t)
        bg = np.empty((H, W, 3), np.float32)
        bg[:] = RED
        self._kerbs(bg, t)
        out = img * (1 - k) + bg * k
        off = (t * 420) % 104
        c.over(out, lanes(16, H + 104, off=-off), W / 2 - 8, 0, .9 * k)
        ang = 180 * fx.spring(t, a + .75, 1.15, .72)
        live = cv2.resize(img, (810, 1440), interpolation=cv2.INTER_AREA)
        m = c.rrect(810, 1440, max(2, int(46 * k)))[..., None]
        front = np.concatenate([live * m, m * 255], -1)
        s = c.lerp(W / 810, 1.0, k)
        fx.card3d(out, front, W / 2, H / 2 + 10 * math.sin(t * 2) * k, 4 * math.sin(t * 1.3) * k, ang + 5 * math.sin(t) * k, 0, s,
                  0, 2200, 1, .4, .55 * k, back=fx.light_sweep(g["back"], c.prog(t, a + 1.5, 1.3), strength=.13))
        return out

    def _photo(self, t, g):
        """A branded picture with a slow push and the spoken line."""
        a, e = g["t0"], min(g["t1"], self.end)
        u = c.clamp((t - a + .4) / (e - a + .8))
        s = c.lerp(1.02, 1.13, u)
        px, py = {"wheel": (-40, 0), "keys": (0, -30)}.get(g["photo"], (0, 20))
        M = np.float32([[s, 0, W / 2 * (1 - s) + px * (u - .5)], [0, s, H / 2 * (1 - s) + py * (u - .5)]])
        img = cv2.warpAffine(self.im[g["photo"]], M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        img = img * (1 - np.minimum(self.low * 1.45, .86))
        for b in g["beats"]:
            self._kin(img, t, b["rows"], 1365, b["out"])
        return img

    def _steps(self, i, t, g):
        """Split-screen explainer: the live shot drops into a card; up to three milestones land on a road above it."""
        a, b = g["t0"], g["beats"][0]
        k = c.clamp(fx.spring(t, a - .02, 1.3, .8), 0, 1.0)
        img, _, _ = self._shot(i, t, True)
        out = np.empty((H, W, 3), np.float32)
        out[:] = np.float32(PAPER)
        last = g["steps"][-1][1] if g["steps"] else a
        for n, (s, sz, ts) in enumerate(((b["label"], 190, a + .3), (b.get("sub", ""), 134, last + .5))):
            if not s:
                continue
            p = trim(mix(s.upper(), 1, fit([(s.upper(), 1, INK, 0)], 1, sz, W - 168), RED if n else INK)[0])
            e = fx.expo(t, ts, .5)
            cut = int(p.shape[0] * e)
            if cut > 2:
                c.over(out, p[:cut], 84, 232 + n * 160 + (1 - e) * p.shape[0])
        # road
        x0, x1, yr = 84, W - 84, 836
        n = len(g["steps"])
        L = np.interp(t, [x for _, x in g["steps"]] + [last + 1.2], [.1 + .35 * x for x in range(n)] + [1]) if n else 0
        road = c.card(x1 - x0, 58, 12, INK)
        c.over(out, road[:, :max(2, int((x1 - x0) * fx.expo(t, a + .45, .8)))], x0, yr)
        for x in range(x0 + 34, x1 - 60, 92):
            if x < x0 + (x1 - x0) * fx.expo(t, a + .45, .8):
                out[yr + 26:yr + 32, x:x + 50] = YEL if x < x0 + (x1 - x0) * L else WHITE
        for n, (s, ts) in enumerate(g["steps"]):
            ts -= .05
            if t < ts:
                continue
            x, st = 150 + n * 312, self._mini(n)
            sc = max(.02, fx.spring(t, ts, 1.9, .5))
            fx.put(out, st, x, yr - st.shape[0] * sc / 2 + 4, sc, 0, 1, shadow=.18)
            for m, l in enumerate(s.split(" ", 1)):
                p = trim(mix(l, 0, fit([(l, 0, INK, 0)], 0, 42, 190), INK)[0])
                c.over(out, p, x + 72, yr - 128 + m * 50, fx.smooth(t, ts + .15, .25))
        # the live shot, in a red-ringed card the exact width of the clip
        cw = min(self.wide.pw - 28, 836)
        x0 = int(c.clamp(W / 2 - cw / 2 - self.ox, self.wide.mx, W - self.wide.mx - cw))
        xd = (W - cw) // 2
        y1 = int(c.lerp(H, 944, k))
        h = H - y1
        y0 = int(c.clamp(430 - self.oy + 40, 0, H - 976))       # keeps the mouth above the app's own buttons
        if h > 20:
            m = c.rrect(cw, 1100, 46)[:h][..., None]
            b = c.rrect(cw + 24, 1112, 58)[:h + 12][..., None]
            yb = max(0, y1 - 12)
            reg = out[yb:H, xd - 12:xd + cw + 12]
            b = b[-reg.shape[0]:] if b.shape[0] > reg.shape[0] else b
            reg[:] = reg * (1 - b) + np.float32(RED) * b
            sl = img[y0:y0 + h, x0:x0 + cw]
            out[y1:H, xd:xd + cw] = out[y1:H, xd:xd + cw] * (1 - m) + sl * m
        fx.put(out, self.pos, 84 + 152, 136, .475)
        return out

    @lru_cache(4)
    def _mini(self, n):
        p = stone(118, 176, .36)
        q = tx(str(n + 1), "bebas", 110, INK)
        c.over(p, q, 59 - q.shape[1] / 2, 80)
        return p

    @staticmethod
    def _wipe(img, t, t0):
        """Kerb wipe: angled black-and-white kerb blocks led by a red band."""
        d = t - (t0 - .26)
        if not 0 <= d < .62:
            return
        ys, xs = fx.grid(H, W)
        u, span = xs + ys * .36, W + H * .36
        p = c.clamp(d / .60)
        lead = p * p * (3 - 2 * p) * span * 2.05
        blk = (np.floor((ys - xs * .36) / 150) % 2)
        for wd, off, col in ((.20, 0, RED), (.70, .20, None), (.10, .90, RED)):
            hi = lead - off * span
            m = (np.clip(hi - u, 0, 1) * np.clip(u - hi + wd * span, 0, 1))[..., None]
            cc = np.float32(col) if col else blk[..., None] * (np.float32(WHITE) - np.float32(INK)) + np.float32(INK)
            img *= 1 - m
            img += m * cc

    def _endcard(self, t):
        u = t - self.end
        s = 1.16 - .10 * fx.smooth(u, 0, END)
        M = np.float32([[s, 0, W / 2 * (1 - s)], [0, s, 1290 * (1 - s) + 190]])
        img = cv2.warpAffine(self.im["road"], M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        ys = np.arange(H, dtype=np.float32)
        g = np.clip(1 - (ys - 900) / 330, 0, 1)[:, None, None]
        g = .94 * g * g * (3 - 2 * g)
        img = img * (1 - g) + np.float32(INK) * g
        lg = cv2.resize(self.logo, (620, round(self.logo.shape[0] * 620 / 760)), interpolation=cv2.INTER_AREA)
        e = fx.spring(u, .22, 1.6, .7)
        fx.put(img, fx.light_sweep(lg, c.prog(u, 1.2, 1.0), strength=.16), W / 2, 330 + 50 * (1 - e), .9 + .1 * e, 0, c.clamp((u - .2) / .2))
        p = tx(self.contact["cta"].upper(), "bebas", c.fit_size(self.contact["cta"].upper(), "bebas", 900) if len(self.contact["cta"]) > 15 else 176)
        g1 = fx.expo(u, .5, .6)
        cut = int(p.shape[0] * g1)
        if cut > 2:
            c.over(img, p[:cut], W / 2 - p.shape[1] / 2, 508 + (1 - g1) * p.shape[0])
        q = fx.spring(u, .85, 1.7, .55)
        if u > .85:
            b = c.card(908, 176, 28, RED)
            n = tx(self.contact["phone"], "bebas", 150)
            c.over(b, n, 454 - n.shape[1] / 2, 88 - n.shape[0] / 2)
            pulse = 1 + .018 * max(0, math.sin((u - 2) * 4.2)) * (u > 2)
            fx.put(img, fx.light_sweep(b, c.prog(u, 1.8, .9), strength=.16), W / 2, 772, max(.02, q) * pulse, 0, 1, shadow=.4)
        for k, (s_, key, sz) in enumerate(((self.contact["website"], "fira-b", 54), (self.contact["area"], "fira-m", 46))):
            z = tx(s_, key, sz)
            o = fx.smooth(u, 1.15 + .15 * k, .3)
            c.over(img, z, W / 2 - z.shape[1] / 2, 902 + k * 78 + 20 * (1 - o), o)
        return img

    def _plate(self):
        """The full logo on a white plate: stays on screen whenever the client talks."""
        p = c.card(330, 138, 20, WHITE)
        l = png("logos/logo-compact-positive.png", 286)
        c.over(p, l, 22, 69 - l.shape[0] / 2)
        return p

    def _kerbs(self, img, t, w=30):
        ys = (np.arange(H) + t * 240) % 240 < 120
        col = np.where(ys[:, None], np.float32(INK), np.float32(WHITE))[:, None]
        img[:, :w] = col
        img[:, W - w:] = col

    def _portrait(self, i, t, lines, t0, bg, ringc, logo):
        """Cut-out effect: the speaker steps out of a giant Brammas roundel, title behind them."""
        img, a = self.wcam.place(i, t, *self.clip_frame)
        cam = self.wcam.at(t)
        M = np.float32([[1, 0, self.ox], [0, 1, self.oy]])
        img = cv2.warpAffine(img, M, (W, H), borderMode=cv2.BORDER_REPLICATE)
        a = cv2.warpAffine(a, M, (W, H))
        soft = cv2.GaussianBlur(img, (0, 0), 2.0)
        img = c.grade(img + (img - soft) * self.sharp, contrast=1.05, sat=1.03, warm=.004, gamma=1.03)
        out = np.empty((H, W, 3), np.float32)
        out[:] = bg
        self._kerbs(out, t)
        # slow pulse rings, like the mark radiating
        for k in range(2):
            q = ((t * .35 + k * .5) % 1)
            rr = RI + 40 + 260 * q
            m = np.clip(3 - np.abs(self.dist - rr), 0, 1)[..., None] * .22 * (1 - q)
            out = out * (1 - m) + np.float32(ringc) * m
        self._kerbs(out, t)
        out = out * (1 - self.disc) + np.float32(WHITE) * self.disc
        out = out * (1 - self.ring) + np.float32(ringc) * self.ring
        back = c.layer()
        self._title(back, lines, t, t0, 1e9, 440, cam)
        out = out * (1 - back[..., 3:] / 255) + back[..., :3]
        am = np.clip((a - .30) / .5, 0, 1) * self.region
        ed = cv2.dilate(am, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (17, 17)))
        ed = cv2.GaussianBlur(ed, (0, 0), 1.2) * self.region
        sh = cv2.GaussianBlur(cv2.resize(ed, (W // 4, H // 4)), (0, 0), 7)
        sh = cv2.resize(np.roll(sh, 5, 0), (W, H)) * self.region * .30
        out *= 1 - sh[..., None]
        out = out * (1 - ed[..., None]) + np.float32(WHITE) * ed[..., None]
        out = out * (1 - am[..., None]) + img * am[..., None]
        fx.put(out, logo, W / 2, 158, .6, 0, 1)
        return out

    def _drive(self, i, t, g):
        """The animated drive, with the speaker still talking in a small roundel."""
        img = g["roads"].frame(t)
        ys = np.arange(H, dtype=np.float32)
        f = np.clip(1 - (ys - 520) / 170, 0, 1)[:, None, None]
        img = img * (1 - f) + np.float32(PAPER) * f
        self._kerbs(img, t)
        fx.put(img, self.pos, W / 2, 158, .6)
        for k, row in enumerate(g["title"]):
            a = row[0][3] - .05
            if t < a:
                continue
            s, col = " ".join(w[0] for w in row), (RED, INK)[k]
            sz = fit([(s, 1, col, 0)], 1, (218, 176)[k], 920)
            p = trim(mix(s, 1, sz, col)[0])
            fx.put(img, p, W / 2, 345 + k * 152, max(.02, c.lerp(1.7, 1, fx.spring(t, a, 2.1, .52))), 0, c.clamp((t - a) / .07))
        # the speaker, bottom left, clear of the app's buttons
        v, _ = self.wide.place(self.clip_frame[0], self.clip_frame[1])
        v = c.grade(v, contrast=1.05, sat=1.03, warm=.004, gamma=1.03)
        fb = self.wide.face_box(int((g["t0"] + min(g["t1"], self.end)) / 2 * self.fps))
        n, R = 620, 152
        x0, y0 = int(np.clip(fb[0] - n / 2, self.wide.mx, W - self.wide.mx - n)), int(np.clip(fb[1] - n * .47, 0, H - n))
        d = cv2.resize(v[y0:y0 + n, x0:x0 + n], (2 * R, 2 * R), interpolation=cv2.INTER_AREA)
        z = 2 * R + 32
        gy, gx = np.mgrid[0:z, 0:z].astype(np.float32)
        rr = np.hypot(gx - z / 2 + .5, gy - z / 2 + .5)
        b = c.fill(np.clip(R + 16 - rr, 0, 1), RED)
        m = np.clip(R - rr, 0, 1)[16:-16, 16:-16, None]
        b[16:-16, 16:-16] = b[16:-16, 16:-16] * (1 - m) + np.concatenate([d * m, m * 255], -1)
        fx.put(img, b, 226, 1436, max(.02, fx.spring(t, g["t0"] - .1, 1.8, .6)), 0, 1, shadow=.35)
        return img

    def _opening(self, u):
        """Branded opening: the Brammas car on a Chennai street, logo first."""
        s = 1.22 - .12 * fx.expo(u, 0, 1.4)
        M = np.float32([[s, 0, 460 * (1 - s) + 30], [0, s, 700 * (1 - s) + 250]])
        img = cv2.warpAffine(self.im["street"], M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        ys = np.arange(H, dtype=np.float32)
        g = np.clip(1 - (ys - 430) / 260, 0, 1)[:, None, None]
        img = img * (1 - g) + np.float32(WHITE) * g
        e = .82 + .18 * fx.spring(u + .12, 0, 2.0, .55)
        fx.put(img, self.full, W / 2, 360, e)
        self._kerbs(img, u)
        return img

    def _iris(self, img, t):
        """Infinite-zoom dive: the camera flies through the red ring of the roundel into the first shot."""
        p = c.clamp((t + .30) / .62)
        rad = 60 + 1500 * p ** 2.4
        d = np.hypot(fx.grid(H, W)[1] - 540, fx.grid(H, W)[0] - 900)
        th = rad * .11 + 6
        inn = np.clip(rad - d, 0, 1)[..., None]
        rg = (np.clip(rad + th - d, 0, 1) * np.clip(d - rad + 1, 0, 1))[..., None]
        return inn, rg

    @staticmethod
    def _tiles(img, t, t0):
        """Pop-art tile flip: a wave of brand tiles turns over and hands the frame to the next shot."""
        d = t - (t0 - .42)
        if not 0 <= d < .95:
            return
        n, m = 4, 7
        w, h = W // n, math.ceil(H / m)
        cols = (RED, WHITE, INK, RED, GREY, RED, INK)
        for y in range(m):
            for x in range(n):
                u = d - (x + y) * .032
                if u <= 0 or u >= .56:
                    continue
                k = math.sin(math.pi / 2 * c.clamp(u / .13)) if u < .28 else math.sin(math.pi / 2 * c.clamp((.56 - u) / .13))
                ww = max(1, int(w * k)) + (2 if k >= .999 else 0)
                x0 = max(0, x * w + (w - ww) // 2)
                img[y * h:(y + 1) * h, x0:x0 + ww] = cols[(x * 3 + y * 2) % 7]

    # ---------- frame ----------
    def frame(self, i, rgb, matte):
        t = i / self.fps
        if i < 0:                                            # the branded opening, before the clip
            img = self._opening(t + INTRO)
            return self._dive(img, self._scene(0, 0.0, *self.first), t) if t > -.30 else img
        img = self._endcard(t) if i >= self.clip.n else self._scene(i, t, rgb, matte)
        if t < .34:
            img = self._dive(self._opening(t + INTRO), img, t)
        for t0, kind in self.trans:
            (self._tiles if kind == "tiles" else self._wipe)(img, t, t0)
        return img

    def _dive(self, under, img, t):
        inn, rg = self._iris(img, t)
        out = under * (1 - inn) + img * inn
        return out * (1 - rg) + np.float32(RED) * rg

    def _scene(self, i, t, rgb, matte):
        self.clip_frame = (rgb, matte)
        g = [x for x in self.groups if x["t0"] <= t + 1e-6][-1]
        b, kind = g["beats"][0], g["kind"]
        if kind == "card":
            return self._card(i, t, g)
        if kind == "roads":
            return self._drive(i, t, g)
        if kind == "photo":
            return self._photo(t, g)
        if kind == "steps":
            return self._steps(i, t, g)
        if kind == "hook":
            two = self._two(b["label"] or self.plan.title)
            lines = [trim(mix(s.upper(), 1, fit([(s.upper(), 1, INK, 0)], 1, 164 if k < len(two) - 1 else 240, 860), RED if k == len(two) - 1 else INK)[0])
                     for k, s in enumerate(two)]
            return self._portrait(i, t, lines, g["t0"] + .25, np.float32(PAPER), RED, self.pos)
        if kind == "strike":
            img = self._portrait(i, t, [], 0, np.float32(PAPER), RED, self.pos)
            boxes = self._kin(img, t, b["rows"], 412, big=172, shade=False, width=860, lead=42)
            when = b["rows"][1][0][3] if len(b["rows"]) > 1 else b["last_t"] + .35
            q = fx.expo(t, when, .35)
            if boxes and q > 0:
                x0, y0, x1, y1 = boxes[0]
                y = (y0 + y1) / 2 + 8
                c.polyline(img, [(x0 - 26, y), (x0 - 26 + (x1 - x0 + 52) * q, y - 20 * q)], RED, 20)
            return img
        if kind == "close":
            img = self._portrait(i, t, [], 0, np.float32(RED), WHITE, self.logo)
            self._kin(img, t, b["rows"], 400, big=160, shade=False, width=860, lead=24, small=72)
            return img
        img, _, _ = self._shot(i, t)
        for b in g["beats"]:
            self._kin(img, t, b["rows"], 1405, b["out"])
        first = next(x for x in self.groups if x["kind"] == "talk")
        if self.tag and g is first:
            q = fx.expo(t, g["t0"] + .45, .5) * (1 - fx.smooth(t, min(g["t1"] - .3, g["t0"] + 6.5), .3))
            if q > .01:
                tag = c.card(330, 62, 14, INK)
                l = trim(mix(self.tag, 0, fit([(self.tag, 0, WHITE, 0)], 0, 36, 290), WHITE)[0])
                c.over(tag, l, 165 - l.shape[1] / 2, 31 - l.shape[0] / 2)
                c.over(img, tag[:, :max(2, int(330 * q))], 72, 350)
        fx.put(img, self.plate, 72 + 165, 200 + 69, 1, 0, 1, shadow=.22)
        return img
