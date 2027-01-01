"""Challenging roads: a Brammas car drives a tilted 3D road through bends, traffic and a narrow street."""
import math
import cv2
import numpy as np
import core as c
import fx

WW, WH = 2600, 6400
INK, WHITE, RED, YEL, PAPER = (19, 22, 22), (255, 255, 255), (182, 30, 34), (245, 184, 28), (244, 245, 244)
HOR, YC, D = 60.0, 1235.0, 1500.0


def spline(P, n=60):
    P = np.float64(P); P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); o = []
    for i in range(1, len(P) - 2):
        t = np.linspace(0, 1, n, endpoint=False)[:, None]
        a, b, d, e = P[i - 1:i + 3]
        o.append(.5 * (2 * b + (d - a) * t + (2 * a - 5 * b + 4 * d - e) * t ** 2 + (3 * b - a - 3 * d + e) * t ** 3))
    return np.vstack(o)


def poly(img, pts, col): cv2.fillPoly(img, [np.round(np.float32(pts) * 16).astype(np.int32)], col, cv2.LINE_AA, 4)


def box(w, h, r, col): return c.card(int(w), int(h), int(r), col)


def vehicle(kind, logo=None):
    """Vehicles from above, nose up."""
    if kind == "car":
        p = c.layer(250, 130)
        for y in (38, 172):
            for x in (4, 110): c.over(p, box(16, 44, 6, INK), x, y)
        c.over(p, box(110, 242, 34, WHITE, ), 10, 4)
        c.over(p, box(90, 40, 14, (60, 68, 70)), 20, 58); c.over(p, box(86, 26, 10, (60, 68, 70)), 22, 196)
        c.over(p, box(22, 8, 4, YEL), 18, 8); c.over(p, box(22, 8, 4, YEL), 90, 8)
        c.over(p, box(22, 8, 3, RED), 18, 236); c.over(p, box(22, 8, 3, RED), 90, 236)
        c.over(p, box(118, 62, 8, RED), 6, 114); c.over(p, box(118, 54, 8, WHITE), 6, 112)
        l = cv2.resize(logo, (108, round(logo.shape[0] * 108 / logo.shape[1])), interpolation=cv2.INTER_AREA)
        c.over(p, l, 11, 139 - l.shape[0] / 2)
        return p
    if kind == "auto":
        p = c.layer(170, 110)
        c.over(p, box(20, 34, 6, INK), 45, 2)
        for x in (4, 90): c.over(p, box(16, 36, 6, INK), x, 118)
        c.over(p, box(90, 146, 30, (46, 120, 66)), 10, 14); c.over(p, box(82, 92, 18, YEL), 14, 44)
        c.over(p, box(66, 18, 8, (60, 68, 70)), 22, 26)
        return p
    if kind == "bus":
        p = c.layer(400, 150)
        c.over(p, box(134, 392, 18, (150, 160, 160)), 8, 4); c.over(p, box(110, 26, 8, INK), 20, 12)
        for y in (90, 220): c.over(p, box(60, 44, 8, (190, 198, 198)), 45, y)
        return p
    if kind == "bike":
        p = c.layer(120, 60)
        c.over(p, box(12, 108, 6, INK), 24, 6); c.over(p, box(48, 8, 4, INK), 6, 30); c.over(p, box(34, 34, 17, RED), 13, 44)
        return p
    p = c.layer(240, 124)
    c.over(p, box(108, 232, 30, (96, 106, 108)), 8, 4); c.over(p, box(88, 36, 12, INK), 18, 56); c.over(p, box(84, 24, 8, INK), 20, 188)
    return p


def sign(kind):
    """Red-bordered triangular warning sign with its own drawn symbol."""
    s = 4; n = 260 * s; img = np.zeros((n, n, 4), np.uint8)
    def tri(m, col):
        cx, cy = n / 2, n * .60; r = n * .52 - m
        P = [(cx + r * math.cos(a), cy + r * math.sin(a)) for a in (-math.pi / 2, math.pi / 6, 5 * math.pi / 6)]
        cv2.fillPoly(img, [np.int32(P)], col, cv2.LINE_AA); cv2.polylines(img, [np.int32(P)], True, col, 20 * s, cv2.LINE_AA)
    tri(20 * s, (*WHITE, 255)); tri(28 * s, (*RED, 255)); tri(62 * s, (*WHITE, 255))
    k = (*INK, 255); q = lambda *a: np.int32([[x * s, y * s] for x, y in a])
    if kind == "bend":
        cv2.polylines(img, [q((112, 200), (112, 172), (148, 152), (148, 128), (124, 110))], False, k, 15 * s, cv2.LINE_AA)
        cv2.fillPoly(img, [q((104, 98), (138, 96), (116, 126))], k, cv2.LINE_AA)
    elif kind == "signal":
        cv2.rectangle(img, (104 * s, 98 * s), (156 * s, 206 * s), k, -1)
        for y, col in ((117, (*RED, 255)), (152, (*YEL, 255)), (187, (46, 140, 76, 255))):
            cv2.circle(img, (130 * s, y * s), 14 * s, col, -1, cv2.LINE_AA)
    elif kind == "traffic":
        for x, y, w in ((130, 124, 44), (102, 174, 46), (158, 174, 46)):
            cv2.rectangle(img, (int((x - w / 2) * s), y * s), (int((x + w / 2) * s), (y + 18) * s), k, -1)
            cv2.rectangle(img, (int((x - w / 2 + 8) * s), (y - 14) * s), (int((x + w / 2 - 8) * s), y * s), k, -1)
            for d in (-13, 13): cv2.circle(img, (int((x + d) * s), (y + 20) * s), 6 * s, k, -1, cv2.LINE_AA)
    else:
        for d in (-1, 1):
            cv2.polylines(img, [q((130 + d * 40, 202), (130 + d * 40, 180), (130 + d * 15, 152), (130 + d * 15, 112))], False, k, 13 * s, cv2.LINE_AA)
    img = cv2.resize(img, (260, 260), interpolation=cv2.INTER_AREA).astype(np.float32)
    return img


class Roads:
    def __init__(self, a, e, logo_pos, tx, signs):
        self.a, self.e, self.tx = a, e, tx
        self.logo = logo_pos
        ctl = [(1300, 6400), (1300, 5900), (1300, 5480), (1640, 5160), (1700, 4860), (1080, 4560), (900, 4270), (1300, 3980), (1330, 3600), (1300, 3200), (1300, 2800), (1300, 2400), (1300, 2000), (1300, 1500), (1300, 900), (1300, 0)]
        self.P = spline(ctl); seg = np.hypot(*np.diff(self.P, axis=0).T); self.S = np.r_[0, np.cumsum(seg)]
        self.v = min(930.0, (self.S[-1] - 2900) / max(e - a, 1))   # a long scene drives slower, so the road never runs out
        self.car = vehicle("car", logo_pos)
        self.world = self._world()
        v = {k: vehicle(k) for k in ("auto", "bus", "bike", "grey")}
        # traffic: (kind, y at the start, lane, speed); keep left, so oncoming traffic is on the right
        self.tr = [(v[k], y, x, sp) for k, y, x, sp in (("grey", 2950, -72, -250), ("bike", 2780, -118, -250), ("auto", 2560, -70, -250), ("bus", 2060, -78, -250), ("bike", 1560, -112, -250))]
        # vehicles ahead in the same lane keep a steady gap: (kind, gap along the road, lane)
        self.lead = [(v[k], g, x) for k, g, x in (("auto", 600, 70), ("bike", 860, 112), ("bus", 1180, 74), ("grey", 1640, 74), ("auto", 2000, 70))]
        self.signs = []
        for n, (kind, lab, at) in enumerate(signs):
            side = -1 if n % 2 else 1
            t0 = max(.2, at - a - .05)
            wy = self.at(self.dist(t0))[1] - 830                      # stands ahead of the car when she says the word
            k = np.abs(self.P[:, 1] - wy).argmin()
            self.signs.append((sign(kind), lab, 1.0, (self.P[k, 0] + side * 420, wy), t0))

    def dist(self, u):
        return 300 + self.v * u + 40 * math.sin(u * 2.2)

    def at(self, s):
        x, y = np.interp(s, self.S, self.P[:, 0]), np.interp(s, self.S, self.P[:, 1])
        x2, y2 = np.interp(s + 24, self.S, self.P[:, 0]), np.interp(s + 24, self.S, self.P[:, 1])
        return x, y, math.atan2(x2 - x, y - y2)

    def _world(self):
        w = np.empty((WH, WW, 3), np.uint8); w[:] = PAPER; rng = np.random.default_rng(5)
        P = self.P; T = np.gradient(P, axis=0); T /= np.hypot(*T.T)[:, None]; N = np.stack([-T[:, 1], T[:, 0]], 1)
        y = P[:, 1]
        q = np.clip((2250 - y) / 260, 0, 1) * np.clip((y - 620) / 200, 0, 1); q = q * q * (3 - 2 * q)
        self.hw = 172 - 84 * q                                        # the road narrows to one lane
        def near(x, yy, m):
            d = np.hypot(P[:, 0] - x, P[:, 1] - yy); k = d.argmin(); return d[k] < self.hw[k] + m
        # city blocks and trees
        for _ in range(900):
            bw, bh = rng.integers(130, 300, 2); x, yy = rng.integers(0, WW - bw), rng.integers(0, WH - bh)
            pts = [(x + i * bw / 4, yy + j * bh / 4) for i in range(5) for j in range(5)]
            narrow = 750 < yy < 2050
            if any(near(px, py, 26 if narrow else 105) for px, py in pts): continue
            r = w[yy:yy + bh, x:x + bw]
            if (r != PAPER).any(): continue
            g = int(rng.integers(206, 226)); cv2.rectangle(w, (x + 14, yy + 14), (x + bw - 2, yy + bh - 2), (178, 184, 183), -1)
            cv2.rectangle(w, (x + 4, yy + 4), (x + bw - 14, yy + bh - 14), (g, g + 3, g + 2), -1)
            cv2.rectangle(w, (x + 20, yy + 20), (x + bw - 30, yy + bh - 30), (g + 14, g + 16, g + 15), 4)
        L = P + N * self.hw[:, None]; R = P - N * self.hw[:, None]
        for sd in (1, -1):                                            # kerb blocks
            e = P + N * ((self.hw + 9) * sd)[:, None]; s = np.r_[0, np.cumsum(np.hypot(*np.diff(e, axis=0).T))]
            for k in range(int(s[-1] // 60)):
                a = np.stack([np.interp(np.linspace(k * 60, k * 60 + 60, 6), s, e[:, j]) for j in (0, 1)], 1)
                cv2.polylines(w, [np.int32(a * 16)], False, INK if k % 2 else WHITE, 22, cv2.LINE_AA, 4)
        for i in range(len(P) - 1): poly(w, [L[i], L[i + 1], R[i + 1], R[i]], (38, 43, 44))
        cv2.polylines(w, [np.int32(P * 16)], False, (38, 43, 44), 60, cv2.LINE_AA, 4)
        for k in range(int(self.S[-1] // 110)):                       # centre line, missing on the narrow street
            x, yy, _ = self.at(k * 110)
            if 760 < yy < 2120: continue
            a = [self.at(k * 110 + d)[:2] for d in range(0, 61, 12)]
            cv2.polylines(w, [np.int32(np.array(a) * 16)], False, WHITE, 9, cv2.LINE_AA, 4)
        for x, yy in ((1255, 1790), (1345, 1560), (1262, 1330)):      # potholes
            cv2.ellipse(w, (x, yy), (34, 22), 12, 0, 360, (12, 14, 14), -1, cv2.LINE_AA); cv2.ellipse(w, (x, yy), (36, 24), 12, 0, 360, (92, 98, 98), 4, cv2.LINE_AA)
        for _ in range(420):
            x, yy = rng.integers(60, WW - 60), rng.integers(60, WH - 60); r = int(rng.integers(26, 46))
            if near(x, yy, 34 + r) or (np.abs(w[yy, x].astype(int) - PAPER) > 2).any(): continue
            cv2.circle(w, (x + 8, yy + 10), r, (196, 202, 200), -1, cv2.LINE_AA); cv2.circle(w, (x, yy), r, (92, 128, 98), -1, cv2.LINE_AA); cv2.circle(w, (x - r // 4, yy - r // 4), r // 2, (120, 156, 124), -1, cv2.LINE_AA)
        return cv2.GaussianBlur(w, (0, 0), .8)

    def H(self, cx, cy, s=1.0):
        # world (wx, wy) -> screen, with everything ahead of the car falling away to the horizon
        A = np.float64([[1, 0, -cx], [0, -1, cy], [0, 0, 1]])
        B = np.float64([[s, 560 / D, 612], [0, HOR / D, YC], [0, 1 / D, 1]])
        return B @ A

    def _put(self, img, M, patch, x, y, ang, sh=True, sc=1.0):
        h, w = patch.shape[:2]; co, si = math.cos(ang) * sc, math.sin(ang) * sc
        Q = np.float64([[co, -si, x - co * w / 2 + si * h / 2], [si, co, y - si * w / 2 - co * h / 2], [0, 0, 1]])
        if sh:
            S = Q.copy(); S[0, 2] += 12; S[1, 2] += 14
            m = cv2.warpPerspective(cv2.GaussianBlur(patch[..., 3], (0, 0), 5), M @ S, (c.W, c.H)) / 255 * .45
            img *= (1 - m)[..., None]
        o = cv2.warpPerspective(patch, M @ Q, (c.W, c.H), flags=cv2.INTER_LINEAR)
        img *= 1 - o[..., 3:] / 255; img += o[..., :3]

    def frame(self, t):
        u = t - self.a
        s = self.dist(u)
        x, y, ang = self.at(s)
        xs = np.mean([self.at(s + d)[0] for d in range(-200, 700, 60)])   # the camera looks into the bend
        N = (math.cos(ang), math.sin(ang)); hw = np.interp(s, self.S, self.hw)
        off = 76 * np.clip((hw - 88) / 84, 0, 1)
        cx, cy = x - N[0] * off, y - N[1] * off
        M = self.H(.45 * xs + .55 * cx, cy, 1.0)
        img = cv2.warpPerspective(self.world, M, (c.W, c.H), flags=cv2.INTER_LINEAR, borderValue=PAPER).astype(np.float32)
        # the road already driven turns lane yellow
        lay = np.zeros((c.H, c.W, 4), np.float32); pts = np.float64([[self.at(k)[:2] for k in np.arange(max(0, s - 900), s - 90, 30)]])
        if pts.shape[1] > 2 and y > 2150 + 0:
            pr = cv2.perspectiveTransform(pts, M)[0]; c.polyline(img, pr, YEL, 9)
        for p, y0, lane, sp in self.tr:
            yy = y0 - sp * u; k = np.abs(self.P[:, 1] - yy).argmin(); xx = self.P[k, 0]
            T = self.P[min(k + 3, len(self.P) - 1)] - self.P[k]; an = math.atan2(T[0], -T[1])
            if cy - 2600 < yy < cy + 640: self._put(img, M, p, xx - lane * math.cos(an), yy - lane * math.sin(an), an + (math.pi if lane < 0 else 0))
        for p, gap, lane in self.lead:
            x3, y3, a3 = self.at(s + gap)
            o3 = lane * (.25 + .75 * np.clip((np.interp(s + gap, self.S, self.hw) - 88) / 84, 0, 1))
            self._put(img, M, p, x3 - o3 * math.cos(a3), y3 - o3 * math.sin(a3), a3)
        self._put(img, M, self.car, cx, cy, ang, sc=1.12)
        # signs stand up out of the ground
        for p, lab, _, (wx, wy), t0 in self.signs:
            if u < t0: continue
            q = cv2.perspectiveTransform(np.float64([[[wx, wy]]]), M)[0, 0]; d = 1 + (cy - wy) / D
            if d < .62 or d > 3.2 or q[1] > 1500: continue
            e = fx.spring(u, t0, 1.9, .5); k = max(.02, e) * float(np.clip(1.15 / d, .84, 1.05)) * (1 - fx.smooth(float(q[1]), 1090, 130))
            if k < .03: continue
            qx = float(np.clip(q[0], 190, 880)); g = q[1]
            c.over(img, c.card(max(4, int(12 * k)), max(4, int(110 * k)), 3, INK), qx - 6 * k, g - 110 * k)
            lb = self.tx(lab, "fira-b", 46); w2 = lb.shape[1] + 44; pl = c.card(w2, 78, 14, INK); c.over(pl, lb, 22, 39 - lb.shape[0] / 2)
            fx.put(img, p, qx, g - (110 + 150 + 66) * k, k, 0, 1, shadow=.3); fx.put(img, pl, qx, g - 116 * k, k, 0, 1, shadow=.3)
        return img
