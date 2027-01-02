"""Full-body dancer version of /scrapbook-collage, for clips shot on a flat green background.

usage: PY scrapbook_dance.py <clip.mp4> <plan.json> <out_stem> [--check]
  --check   contact sheet only (<out_stem>_check.jpg)
  default   <out_stem>.mp4 (silent, 1080x1920) and <out_stem>_sticker.mov (dancer only, transparent)
Reuses the skill's paper, ransom letters, tape and stamp. Differs in three ways: the cut-out is a colour key (clean
hands and feet), the framing fits the whole body, and plan.json times the beats to dance hits instead of words.
"""
import json
import multiprocessing as mp
import subprocess
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np

SKILL = Path(__file__).resolve().parents[1] / ".claude/skills/arcads-cut/engine"
sys.path.insert(0, str(SKILL))
import core as c  # noqa: E402
import fx  # noqa: E402
import prep  # noqa: E402
from styles import scrapbook_collage as sc  # noqa: E402

BOX = (50, 620, 1030, 1850)  # where the dancer may move on the page: x0, y0, x1, y1


def key(rgb):
    """Alpha and despilled colour from a green background."""
    f = rgb.astype(np.float32)
    lim = np.maximum(f[..., 0], f[..., 2])
    spill = f[..., 1] - lim
    bg = max(40.0, float(np.median(np.concatenate([spill[:, :20].ravel(), spill[:, -20:].ravel()]))))
    a = 1 - np.clip((spill / bg - 0.12) / 0.5, 0, 1)
    f[..., 1] = np.minimum(f[..., 1], lim)
    return f, a


def body(a):
    """Keep the dancer, drop specks and backdrop shading that hangs off the top or sides of the frame."""
    n, lab, st, _ = cv2.connectedComponentsWithStats((a > 0.5).astype(np.uint8), connectivity=8)
    if n < 2:
        return a * 0
    area = st[1:, cv2.CC_STAT_AREA]
    x, y, w, h = st[1:, 0], st[1:, 1], st[1:, 2], st[1:, 3]
    main = np.abs(x + w / 2 - a.shape[1] / 2) < a.shape[1] * 0.35
    big = np.argmax(np.where(main & ((y > 2) | (h > a.shape[0] * 0.5)), area, 0))
    area = np.where(area > area[big], 0, area)
    edge = (y <= 2) | (x <= 2) | (x + w >= a.shape[1] - 2)
    edge[big] = False
    keep = np.isin(lab, 1 + np.nonzero((area > 0.02 * area.max()) & ~edge)[0]).astype(np.uint8)
    return a * cv2.dilate(keep, np.ones((5, 5), np.uint8))


class Dance(sc.Style):
    def __init__(self, clip):
        super().__init__(clip, {})
        x0, y0, x1, y1 = clip.meta["bbox"]
        bx0, by0, bx1, by1 = BOX
        self.s = min((bx1 - bx0) / (x1 - x0), (by1 - by0) / (y1 - y0))
        self.off = (540 - self.s * (x0 + x1) / 2, by1 - self.s * y1)

    def cut(self, i, rgb):
        """Die-cut sticker (premultiplied RGBA canvas) with its slap-down spring; returns (layer, lift)."""
        f, a = key(rgb)
        a = body(a)
        T = np.float32([[self.s, 0, self.off[0]], [0, self.s, self.off[1]]])
        f = cv2.warpAffine(f, T, (c.W, c.H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        a = np.clip(cv2.warpAffine(a, T, (c.W, c.H), flags=cv2.INTER_LINEAR), 0, 1)
        hard = (a > 0.5).astype(np.uint8)
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (35, 35))
        ring = cv2.dilate(hard, k)
        ring = cv2.morphologyEx(ring, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (21, 21)))
        ring = cv2.GaussianBlur(ring.astype(np.float32), (0, 0), 1.3)
        p = c.grade(np.clip(f, 0, 255), contrast=1.08, sat=1.08)
        rgbo = p * a[..., None] + 250 * (1 - a[..., None])
        st = np.concatenate([rgbo * ring[..., None], ring[..., None] * 255], -1).astype(np.float32)
        tg = self.tg(i)
        e = fx.spring(tg, 0.16, 2.2, 0.5) if tg >= 0.16 else 0.0
        bx, by, br = self.boil("st", i, 1.6, 0.5)
        M = cv2.getRotationMatrix2D((540, 1800), br, 1.14 - 0.14 * e)
        M[:, 2] += (bx, by)
        return cv2.warpAffine(st, M, (c.W, c.H), flags=cv2.INTER_LINEAR, borderValue=0), 1 - e

    def sticker(self, img, i, t, canvas, a):
        st, lift = self.cut(i, self._rgb)
        up = max(lift, 0)
        sm = cv2.resize(st[..., 3], (c.W // 4, c.H // 4), interpolation=cv2.INTER_AREA)
        sh = cv2.resize(cv2.GaussianBlur(sm, (0, 0), 3 + 6 * up), (c.W, c.H)) / 255
        sh = np.roll(np.roll(sh, int(16 + 30 * up), 0), int(10 + 16 * up), 1)
        img *= 1 - sh[..., None] * (0.5 - 0.15 * up)
        c.over(img, st)
        self._st = st

    def sub_piece(self, img, i, t, k, canvas):
        """Cream scrap under the closing stamp, so red ink reads over the black paper."""
        b = self.B[-1]
        L = b["key_t"] + 0.06
        tg = self.tg(i)
        if self.n > 1 and tg >= L:
            w, h = self.tx(b["sub"].upper(), "archivo", 64, sc.RED, None, 0.06)[0].shape[1] + 130, 150
            if "scrap" not in self.tapes:
                m = sc.torn(w, h, 21, 6, "tblr", 1.2)
                self.tapes["scrap"] = np.concatenate([sc.paper_tex(h, w, (246, 240, 224), 8, 2, 2) * m[..., None],
                                                      m[..., None] * 255], -1)
            e = fx.spring(tg, L, 2.4, 0.55)
            bx, by, br = self.boil("scrap", i, 1.2, 0.4)
            fx.put(img, self.tapes["scrap"], 560 - (1 - e) * 900 + bx, 528 + by, rot=-6 + br, shadow=0.3, sblur=5, sdy=4)
        super().sub_piece(img, i, t, k, canvas)

    def doodles(self, img, i, t):
        """Marker stars, drawn lower than in the original so they clear the stamp."""
        up = np.zeros_like(img)
        up[:] = -1
        super().doodles(up, i, t)
        up = np.roll(up, int(self.P.star_dy or 130), 0)  # plan.json can push them lower (raised arms)
        hit = np.clip(up[..., 0:1] / sc.YEL[0], 0, 1)
        img[:] = img * (1 - hit) + np.float32(sc.YEL) * hit

    def draw(self, i, rgb):
        self._rgb = rgb
        return self.frame(i, rgb, np.zeros(rgb.shape[:2], np.uint8))


def analyse(src, plan, cache):
    meta = prep.probe(src)
    boxes, n = [], 0
    for rgb in prep.frames(src, meta["w"], meta["h"]):
        ys, xs = np.nonzero(body(key(rgb)[1]) > 0.5)
        boxes.append([xs.min(), ys.min(), xs.max() + 1, ys.max() + 1] if len(xs) else [0, 0, meta["w"], meta["h"]])
        n += 1
    b = np.array(boxes)
    meta["n"] = n
    meta["bbox"] = [int(b[:, 0].min()), int(b[:, 1].min()), int(b[:, 2].max()), int(b[:, 3].max())]
    json.dump(meta, open(cache / "meta.json", "w"))
    json.dump([[meta["w"] / 2, meta["h"] / 4, 80, 80]] * n, open(cache / "face.json", "w"))
    json.dump([], open(cache / "words.json", "w"))
    cv2.imwrite(str(cache / "plate.png"), np.zeros((64, 36, 3), np.uint8))
    (cache / "plan.json").write_text(Path(plan).read_text())
    print("bbox", meta["bbox"], "of", meta["w"], meta["h"], "fps", meta["fps"], "n", n, flush=True)


def work(a):
    """Render frames k, k+step, ... as PNG: the page, and the dancer alone with alpha."""
    src, cache, k, step, every = a
    cv2.setNumThreads(1)
    clip = c.Clip(src, cache)
    st = Dance(clip)
    for i, rgb in clip.frames():
        if i % every or (i // every) % step != k:
            continue
        img = c.to_u8(st.draw(i, rgb))
        cv2.imwrite(f"{cache}/p{i:04d}.png", img[..., ::-1], [cv2.IMWRITE_PNG_COMPRESSION, 1])
        al = st._st[..., 3:4]
        col = np.clip(st._st[..., :3] * 255 / np.maximum(al, 1), 0, 255)
        cv2.imwrite(f"{cache}/s{i:04d}.png", np.concatenate([col[..., ::-1], al], -1).astype(np.uint8),
                    [cv2.IMWRITE_PNG_COMPRESSION, 1])


def main():
    src, plan, out = sys.argv[1:4]
    check = "--check" in sys.argv
    with tempfile.TemporaryDirectory() as d:
        cache = Path(d)
        analyse(src, plan, cache)
        w = mp.cpu_count()
        with mp.get_context("spawn").Pool(w) as p:
            p.map(work, [(src, d, k, w, 8 if check else 1) for k in range(w)])
        fps = json.load(open(cache / "meta.json"))["fps"]
        if check:
            fs = sorted(cache.glob("p[0-9]*.png"))
            ims = [cv2.imread(str(f))[..., ::-1].astype(np.float32) for f in fs]
            c.contact_sheet(ims, [f"{int(f.stem[1:]) / fps:.2f}s" for f in fs], out + "_check.jpg")
            return
        ff = ["ffmpeg", "-v", "error", "-y", "-framerate", str(fps)]
        a = subprocess.Popen(ff + ["-i", f"{d}/p%04d.png", "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p",
                                   "-movflags", "+faststart", out + ".mp4"])
        b = subprocess.Popen(ff + ["-i", f"{d}/s%04d.png", "-c:v", "prores_ks", "-profile:v", "4444",
                                   "-pix_fmt", "yuva444p10le", "-qscale:v", "13", out + "_sticker.mov"])
        if a.wait() or b.wait():
            sys.exit("encode failed")


if __name__ == "__main__":
    main()
