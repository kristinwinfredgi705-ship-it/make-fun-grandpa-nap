#!/usr/bin/env python3
"""Grandpa Napping Through His Own Birthday Surprise.

Pure standard library. The whole 1024x1024 picture is rasterised
from geometry at twice final size and box-downsampled, so every
run writes byte-identical bytes to /output/entry.png. No external
assets, no embedded image: every shape below is drawn in code.

Scene: grandpa fast asleep, seated in his big armchair at the
centre, knees bent and slippers on, party hat slipped sideways,
mouth open mid-snore, Zzz drifting up -- while his family freezes
mid-surprise around him: his daughter tiptoeing in with a
candle-lit cake, his son caught mid-blow on a party horn, a
grandchild front and centre shushing everyone, and the dog asleep
in its own party hat. Balloons, bunting and confetti burst around
the calm sleeper.
"""

import math
import os
import struct
import zlib

S = 2                      # supersample factor
W = H = 1024 * S
OUT = 1024

# palette (warm living room)
WALL = (250, 226, 190)
WALL_LO = (244, 205, 160)
FLOOR = (176, 118, 76)
FLOOR_DK = (150, 96, 58)
RUG = (196, 74, 74)
RUG_IN = (222, 120, 104)
INK = (58, 40, 34)
SKIN = (246, 195, 155)
SKIN_DK = (232, 170, 128)
HAIR_W = (238, 238, 240)
CHAIR = (94, 140, 120)
CHAIR_DK = (72, 114, 96)
CHAIR_LT = (118, 164, 140)
SWEATER = (70, 102, 168)
SWEATER_DK = (54, 82, 140)
TROUSER = (96, 84, 78)
SLIPPER = (160, 60, 60)
RED = (220, 64, 64)
ORANGE = (244, 140, 52)
YELLOW = (250, 200, 60)
GREEN = (86, 176, 96)
TEAL = (52, 168, 176)
PINK = (244, 130, 170)
PURPLE = (150, 104, 196)
BLUE = (84, 130, 220)
CREAM = (255, 248, 232)
CAKE = (255, 240, 214)
FROST = (244, 130, 170)
CHOCO = (120, 72, 48)


class Canvas:
    def __init__(self):
        self.px = bytearray(W * H * 3)

    def span(self, y, x0, x1, c):
        if y < 0 or y >= H:
            return
        x0 = max(0, int(x0)); x1 = min(W - 1, int(x1))
        if x1 < x0:
            return
        i = (y * W + x0) * 3
        self.px[i:i + (x1 - x0 + 1) * 3] = bytes(c) * (x1 - x0 + 1)

    def rect(self, x, y, w, h, c):
        for yy in range(int(y), int(y + h)):
            self.span(yy, x, x + w - 1, c)

    def ellipse(self, cx, cy, rx, ry, c):
        for yy in range(int(cy - ry), int(cy + ry) + 1):
            t = (yy - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self.span(yy, cx - dx, cx + dx, c)

    def circle(self, cx, cy, r, c):
        self.ellipse(cx, cy, r, r, c)

    def poly(self, pts, c):
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]; x1, y1 = pts[(i + 1) % n]
                if (y0 <= yy < y1) or (y1 <= yy < y0):
                    xs.append(x0 + (yy - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(yy, xs[i], xs[i + 1], c)

    def line(self, x0, y0, x1, y1, wdt, c):
        r = wdt / 2
        steps = max(2, int(math.hypot(x1 - x0, y1 - y0) / max(1.0, r * 0.6)))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, c)

    def arc(self, cx, cy, rx, ry, a0, a1, wdt, c):
        steps = 60
        prev = None
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
            if prev:
                self.line(prev[0], prev[1], p[0], p[1], wdt, c)
            prev = p

    def rrect(self, x, y, w, h, r, c):
        self.rect(x + r, y, w - 2 * r, h, c)
        self.rect(x, y + r, w, h - 2 * r, c)
        for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                       (x + r, y + h - r), (x + w - r, y + h - r)):
            self.circle(cx, cy, r, c)

    def ring(self, cx, cy, rx, ry, wdt, c):
        self.arc(cx, cy, rx, ry, 0, 2 * math.pi, wdt, c)


def u(v):
    """Design units are in final 1024 space; scale to canvas."""
    return v * S


def balloon(cv, cx, cy, r, c, sway=0):
    # string
    pts = []
    for i in range(21):
        t = i / 20
        pts.append((u(cx + sway * math.sin(t * 5)), u(cy + r * 1.15 + t * 150)))
    for a, b in zip(pts, pts[1:]):
        cv.line(a[0], a[1], b[0], b[1], u(3), INK)
    cv.ellipse(u(cx), u(cy), u(r * 0.86), u(r), c)
    cv.poly([(u(cx - 9), u(cy + r * 0.98)), (u(cx + 9), u(cy + r * 0.98)),
             (u(cx), u(cy + r * 1.18))], c)
    cv.ellipse(u(cx - r * 0.34), u(cy - r * 0.38), u(r * 0.2), u(r * 0.32),
               (255, 255, 255))


def party_hat(cv, cx, cy, w, h, c, tilt=0.0, stripe=CREAM):
    ca, sa = math.cos(tilt), math.sin(tilt)

    def tr(x, y):
        return (u(cx + x * ca - y * sa), u(cy + x * sa + y * ca))

    cv.poly([tr(-w / 2, 0), tr(w / 2, 0), tr(0, -h)], c)
    for t in (0.3, 0.55, 0.8):
        y = -h * t
        half = w / 2 * (1 - t)
        cv.line(*tr(-half, y), *tr(half, y), u(9), stripe)
    tip = tr(0, -h)
    cv.circle(tip[0], tip[1], u(13), YELLOW)


def face(cv, cx, cy, r, skin=SKIN):
    cv.circle(u(cx), u(cy), u(r), skin)
    cv.circle(u(cx - r), u(cy + 4), u(r * 0.22), skin)
    cv.circle(u(cx + r), u(cy + 4), u(r * 0.22), skin)


def eye_open(cv, cx, cy, r=7):
    cv.ellipse(u(cx), u(cy), u(r * 0.75), u(r), CREAM)
    cv.circle(u(cx), u(cy + 1), u(r * 0.42), INK)


def brow(cv, cx, cy, w, lift=0, flip=1):
    cv.arc(u(cx), u(cy + 8 - lift), u(w / 2), u(12),
           math.pi * 1.12, math.pi * 1.88, u(6), INK)


def cheek(cv, cx, cy, r=13):
    cv.ellipse(u(cx), u(cy), u(r), u(r * 0.62), (248, 160, 150))


def draw(cv):
    # ---- room ----
    cv.rect(0, 0, W, u(760), WALL)
    cv.rect(0, u(700), W, u(60), WALL_LO)
    cv.rect(0, u(760), W, u(264), FLOOR)
    for i in range(9):
        cv.line(0, u(786 + i * 30), W, u(786 + i * 30), u(3), FLOOR_DK)
    # picture frame on wall, slightly crooked
    cv.poly([(u(96), u(238)), (u(252), u(222)), (u(258), u(352)),
             (u(102), u(368))], CHOCO)
    cv.poly([(u(112), u(252)), (u(238), u(239)), (u(243), u(340)),
             (u(117), u(353))], (198, 226, 240))
    cv.circle(u(205), u(272), u(20), YELLOW)
    cv.poly([(u(117), u(353)), (u(170), u(296)), (u(214), u(338)),
             (u(243), u(312)), (u(243), u(340))], GREEN)
    # window right with evening light
    cv.rrect(u(806), u(210), u(150), u(210), u(10), CREAM)
    cv.rrect(u(820), u(224), u(122), u(182), u(6), (170, 205, 235))
    cv.line(u(881), u(224), u(881), u(406), u(8), CREAM)
    cv.line(u(820), u(315), u(942), u(315), u(8), CREAM)
    cv.circle(u(912), u(258), u(17), YELLOW)
    # rug
    cv.ellipse(u(512), u(918), u(430), u(96), RUG)
    cv.ellipse(u(512), u(918), u(372), u(76), RUG_IN)
    cv.ellipse(u(512), u(918), u(300), u(56), RUG)

    # ---- bunting across the top ----
    cols = [RED, YELLOW, TEAL, PINK, GREEN, ORANGE, PURPLE, BLUE]
    for row, (y0, sag) in enumerate(((36, 74), (96, 60))):
        pts = []
        for i in range(41):
            t = i / 40
            x = -20 + t * 1064
            y = y0 + sag * 4 * t * (1 - t)
            pts.append((x, y))
        for a, b in zip(pts, pts[1:]):
            cv.line(u(a[0]), u(a[1]), u(b[0]), u(b[1]), u(4), INK)
        for i in range(9):
            t = (i + 0.5) / 9
            x = -20 + t * 1064
            y = y0 + sag * 4 * t * (1 - t)
            cv.poly([(u(x - 34), u(y)), (u(x + 34), u(y)),
                     (u(x), u(y + 62))], cols[(i + row * 3) % len(cols)])

    # ---- balloons bursting at the edges ----
    balloon(cv, 84, 470, 62, RED, sway=10)
    balloon(cv, 168, 408, 54, TEAL, sway=-8)
    balloon(cv, 66, 612, 48, YELLOW, sway=12)
    balloon(cv, 940, 452, 62, PURPLE, sway=-10)
    balloon(cv, 856, 392, 52, ORANGE, sway=8)
    balloon(cv, 962, 600, 46, PINK, sway=-12)

    # ---- grandpa's armchair (centre) ----
    cv.rrect(u(352), u(430), u(320), u(330), u(70), CHAIR_DK)
    cv.rrect(u(372), u(448), u(280), u(300), u(60), CHAIR)
    cv.rrect(u(396), u(470), u(232), u(210), u(48), CHAIR_LT)
    # button tufts
    for bx in (452, 512, 572):
        for by in (512, 572, 632):
            cv.circle(u(bx), u(by), u(6), CHAIR_DK)
    # seat cushion + arms
    cv.rrect(u(388), u(700), u(248), u(76), u(34), CHAIR_LT)
    cv.rrect(u(330), u(612), u(86), u(178), u(40), CHAIR)
    cv.rrect(u(608), u(612), u(86), u(178), u(40), CHAIR)
    cv.ellipse(u(373), u(622), u(43), u(30), CHAIR_LT)
    cv.ellipse(u(651), u(622), u(43), u(30), CHAIR_LT)
    # chair feet
    cv.rect(u(372), u(782), u(26), u(34), CHOCO)
    cv.rect(u(626), u(782), u(26), u(34), CHOCO)

    # ---- grandpa asleep, properly SEATED in the chair ----
    # seat-cushion front edge shows between his knees, so the pose
    # reads as sitting (thighs forward, shins down), never standing
    cv.rrect(u(414), u(744), u(196), u(58), u(26), CHAIR_LT)
    cv.rrect(u(414), u(744), u(196), u(18), u(9), (140, 182, 160))
    # a folded plaid blanket draped over the right armrest, the
    # side the cake tray does not cover (warmth, and his hand
    # rests on it)
    cv.rrect(u(630), u(606), u(64), u(126), u(18), (196, 92, 92))
    for bx in (648, 670):
        cv.line(u(bx), u(612), u(bx), u(726), u(7), (244, 200, 120))
    for by in (640, 672, 704):
        cv.line(u(634), u(by), u(690), u(by), u(7), (244, 200, 120))
    # bent legs: thigh from hip to a forward knee, then shin down
    cv.line(u(466), u(726), u(436), u(792), u(64), TROUSER)
    cv.line(u(558), u(726), u(590), u(792), u(64), TROUSER)
    cv.circle(u(436), u(792), u(33), (110, 96, 88))
    cv.circle(u(590), u(792), u(33), (110, 96, 88))
    cv.line(u(436), u(792), u(434), u(856), u(50), TROUSER)
    cv.line(u(590), u(792), u(594), u(856), u(50), TROUSER)
    # slippers pointing forward off the rug edge
    cv.ellipse(u(424), u(872), u(50), u(24), SLIPPER)
    cv.ellipse(u(606), u(872), u(50), u(24), SLIPPER)
    cv.ellipse(u(402), u(860), u(22), u(12), (196, 92, 92))
    cv.ellipse(u(584), u(860), u(22), u(12), (196, 92, 92))
    # belly in a cardigan, rising with a snore
    cv.ellipse(u(512), u(648), u(118), u(112), SWEATER)
    cv.ellipse(u(512), u(668), u(92), u(88), SWEATER_DK)
    cv.line(u(512), u(560), u(512), u(752), u(7), SWEATER_DK)
    for by in (596, 640, 684, 724):
        cv.circle(u(512), u(by), u(8), YELLOW)
    # breathing arcs either side of the belly: the snore is moving it
    cv.arc(u(512), u(652), u(136), u(96), math.pi * 0.78,
           math.pi * 1.22, u(6), (150, 175, 220))
    cv.arc(u(512), u(652), u(136), u(96), math.pi * -0.22,
           math.pi * 0.22, u(6), (150, 175, 220))
    # confetti has already landed on him and he has not noticed
    cv.poly([(u(452), u(700)), (u(474), u(694)), (u(468), u(712)),
             (u(450), u(710))], PINK)
    cv.poly([(u(556), u(622)), (u(578), u(628)), (u(568), u(644)),
             (u(552), u(638))], YELLOW)
    # arms resting on the chair arms, hands loose
    cv.line(u(424), u(606), u(378), u(672), u(52), SWEATER)
    cv.line(u(600), u(606), u(648), u(672), u(52), SWEATER)
    cv.circle(u(374), u(682), u(26), SKIN)
    cv.circle(u(652), u(682), u(26), SKIN)
    for fx in (-14, 0, 14):
        cv.line(u(374 + fx), u(694), u(374 + fx), u(714), u(11), SKIN)
        cv.line(u(652 + fx), u(694), u(652 + fx), u(714), u(11), SKIN)
    # head tipped back against the cushion, tilted to his left
    hx, hy = 496, 478
    face(cv, hx, hy, 84)
    # white hair at the sides + bald shine
    cv.ellipse(u(hx - 76), u(hy - 18), u(26), u(52), HAIR_W)
    cv.ellipse(u(hx + 78), u(hy - 8), u(24), u(46), HAIR_W)
    cv.ellipse(u(hx - 18), u(hy - 62), u(34), u(16), (252, 214, 180))
    # big white moustache + beard fringe
    cv.ellipse(u(hx), u(hy + 52), u(58), u(30), HAIR_W)
    cv.ellipse(u(hx - 34), u(hy + 38), u(34), u(18), HAIR_W)
    cv.ellipse(u(hx + 34), u(hy + 38), u(34), u(18), HAIR_W)
    # open snoring mouth under the moustache
    cv.ellipse(u(hx + 4), u(hy + 58), u(20), u(26), (122, 52, 52))
    cv.ellipse(u(hx + 4), u(hy + 70), u(13), u(12), PINK)
    # nose
    cv.ellipse(u(hx + 2), u(hy + 18), u(17), u(22), SKIN_DK)
    cv.ellipse(u(hx - 3), u(hy + 10), u(7), u(10), (250, 210, 175))
    # closed happy eyes (curved lines) + bushy brows
    cv.arc(u(hx - 38), u(hy - 16), u(20), u(13),
           math.pi * 0.08, math.pi * 0.92, u(7), INK)
    cv.arc(u(hx + 40), u(hy - 10), u(20), u(13),
           math.pi * 0.08, math.pi * 0.92, u(7), INK)
    cv.line(u(hx - 62), u(hy - 38), u(hx - 16), u(hy - 46), u(13), HAIR_W)
    cv.line(u(hx + 18), u(hy - 42), u(hx + 64), u(hy - 32), u(13), HAIR_W)
    cheek(cv, hx - 58, hy + 22, 16)
    cheek(cv, hx + 62, hy + 26, 16)
    # party hat slipped down over one side of his head, elastic
    # string still hooked under his chin
    party_hat(cv, hx + 52, hy - 58, 104, 128, RED, tilt=0.52)
    cv.line(u(hx + 66), u(hy - 34), u(hx + 30), u(hy + 76), u(4), INK)
    # spectacles slipped down his nose, crooked
    cv.ring(u(hx - 38), u(hy - 4), u(27), u(27), u(5), INK)
    cv.ring(u(hx + 42), u(hy + 4), u(27), u(27), u(5), INK)
    cv.line(u(hx - 11), u(hy), u(hx + 15), u(hy + 4), u(5), INK)
    # Zzz drifting up and away from his mouth, clear of the glasses
    # and of the party horn coming in from the right
    for i, (zx, zy, zs) in enumerate(((604, 446, 28), (652, 380, 42),
                                      (716, 298, 60))):
        c = BLUE if i < 2 else PURPLE
        cv.line(u(zx - zs / 2), u(zy - zs / 2), u(zx + zs / 2),
                u(zy - zs / 2), u(10), c)
        cv.line(u(zx + zs / 2), u(zy - zs / 2), u(zx - zs / 2),
                u(zy + zs / 2), u(10), c)
        cv.line(u(zx - zs / 2), u(zy + zs / 2), u(zx + zs / 2),
                u(zy + zs / 2), u(10), c)
    # snore bubble swelling off the corner of his open mouth, on
    # the side away from the horn so it stays readable
    cv.ring(u(hx - 52), u(hy + 66), u(17), u(17), u(4), (170, 210, 240))
    cv.circle(u(hx - 58), u(hy + 60), u(5), CREAM)

    # ---- daughter tiptoeing in from the left with the cake ----
    dx = 232
    # legs mid-tiptoe
    cv.line(u(dx - 6), u(742), u(dx - 34), u(852), u(40), (70, 70, 110))
    cv.line(u(dx + 22), u(742), u(dx + 52), u(838), u(40), (70, 70, 110))
    cv.ellipse(u(dx - 42), u(864), u(32), u(15), RED)
    cv.ellipse(u(dx + 62), u(850), u(32), u(15), RED)
    # dress
    cv.poly([(u(dx - 52), u(560)), (u(dx + 58), u(560)),
             (u(dx + 84), u(758)), (u(dx - 80), u(758))], TEAL)
    cv.poly([(u(dx - 80), u(758)), (u(dx + 84), u(758)),
             (u(dx + 78), u(716)), (u(dx - 72), u(716))], (38, 140, 150))
    for px_, py_ in ((-30, 640), (26, 676), (-6, 706), (44, 616)):
        cv.circle(u(dx + px_), u(py_), u(9), CREAM)
    # arms stretched out holding the cake tray toward grandpa
    cv.line(u(dx + 40), u(592), u(dx + 128), u(616), u(34), TEAL)
    cv.line(u(dx + 128), u(616), u(dx + 150), u(600), u(26), SKIN)
    cv.line(u(dx - 44), u(592), u(dx + 96), u(640), u(34), TEAL)
    cv.circle(u(dx + 104), u(642), u(17), SKIN)
    # head: hair bun, wide eyes glancing at grandpa, lips pursed
    face(cv, dx, 496, 58)
    cv.ellipse(u(dx - 4), u(448), u(60), u(40), CHOCO)
    cv.circle(u(dx - 44), u(420), u(26), CHOCO)
    cv.ellipse(u(dx - 52), u(500), u(16), u(42), CHOCO)
    party_hat(cv, dx - 26, 448, 72, 92, PINK, tilt=-0.28)
    eye_open(cv, dx + 8, 500, 9)
    eye_open(cv, dx + 42, 500, 9)
    # pupils slid toward grandpa: she is watching him, not the cake
    cv.circle(u(dx + 13), u(501), u(4), INK)
    cv.circle(u(dx + 47), u(501), u(4), INK)
    brow(cv, dx + 8, 478, 30, lift=6)
    brow(cv, dx + 42, 478, 30, lift=6)
    cv.ellipse(u(dx + 30), u(538), u(8), u(10), (196, 84, 84))
    cheek(cv, dx - 34, 528, 13)
    cheek(cv, dx + 52, 528, 11)
    # the cake on its tray, candles lit
    kx, ky = dx + 140, 626
    cv.ellipse(u(kx), u(ky + 66), u(96), u(18), (200, 204, 214))
    cv.rrect(u(kx - 72), u(ky + 6), u(144), u(58), u(12), CAKE)
    cv.rrect(u(kx - 72), u(ky + 6), u(144), u(26), u(12), FROST)
    for i in range(6):
        cv.ellipse(u(kx - 58 + i * 24), u(ky + 34), u(11), u(13), FROST)
    cv.rrect(u(kx - 52), u(ky - 38), u(104), u(46), u(10), CAKE)
    cv.rrect(u(kx - 52), u(ky - 38), u(104), u(20), u(10), (150, 200, 245))
    for i in range(5):
        cv.circle(u(kx - 44 + i * 22), u(ky + 48), u(8),
                  [RED, YELLOW, TEAL, PURPLE, GREEN][i])
    for i, cxo in enumerate((-36, -12, 12, 36)):
        # faint warm halo first, so the lit candles read at a glance
        cv.circle(u(kx + cxo), u(ky - 88), u(15), (253, 240, 205))
        cv.rect(u(kx + cxo - 5), u(ky - 74), u(10), u(38),
                [RED, TEAL, YELLOW, PURPLE][i])
        cv.ellipse(u(kx + cxo), u(ky - 88), u(9), u(16), ORANGE)
        cv.ellipse(u(kx + cxo), u(ky - 83), u(4), u(9), YELLOW)

    # ---- son on the right, frozen mid-blow on a party horn ----
    sx = 796
    cv.line(u(sx - 20), u(740), u(sx - 44), u(856), u(42), (84, 96, 70))
    cv.line(u(sx + 26), u(740), u(sx + 58), u(856), u(42), (84, 96, 70))
    cv.ellipse(u(sx - 52), u(868), u(34), u(16), CHOCO)
    cv.ellipse(u(sx + 68), u(868), u(34), u(16), CHOCO)
    # jumper
    cv.rrect(u(sx - 66), u(556), u(134), u(196), u(36), ORANGE)
    cv.rect(u(sx - 66), u(640), u(134), u(26), (224, 112, 40))
    cv.rect(u(sx - 66), u(700), u(134), u(20), YELLOW)
    # one arm up with a fistful of confetti, other holding the horn
    cv.line(u(sx + 56), u(584), u(sx + 118), u(492), u(38), ORANGE)
    cv.circle(u(sx + 124), u(482), u(22), SKIN)
    cv.line(u(sx - 56), u(584), u(sx - 92), u(528), u(38), ORANGE)
    cv.circle(u(sx - 94), u(520), u(20), SKIN)
    # head: puffed cheeks around the horn, eyes bulging at grandpa
    face(cv, sx, 492, 60)
    cv.ellipse(u(sx), u(444), u(62), u(36), (52, 40, 34))
    cv.ellipse(u(sx - 38), u(530), u(26), u(22), SKIN_DK)
    cv.ellipse(u(sx + 38), u(530), u(26), u(22), SKIN_DK)
    party_hat(cv, sx + 30, 446, 76, 98, TEAL, tilt=0.3)
    eye_open(cv, sx - 24, 492, 11)
    eye_open(cv, sx + 18, 492, 11)
    # pupils slid toward grandpa, checking whether the horn woke him
    cv.circle(u(sx - 29), u(493), u(5), INK)
    cv.circle(u(sx + 13), u(493), u(5), INK)
    brow(cv, sx - 24, 466, 34, lift=8)
    brow(cv, sx + 18, 466, 34, lift=8)
    # party horn unrolling toward grandpa, stopped just short of
    # his ear; the mouthpiece runs unbroken from the cone to lips
    # puckered around its end, between the puffed cheeks
    cv.poly([(u(sx - 96), u(514)), (u(sx - 96), u(536)),
             (u(sx - 176), u(560)), (u(sx - 176), u(492))], PURPLE)
    cv.ellipse(u(sx - 176), u(526), u(14), u(34), (126, 82, 172))
    cv.line(u(sx - 22), u(532), u(sx - 98), u(526), u(17), YELLOW)
    cv.ellipse(u(sx - 20), u(532), u(13), u(11), (196, 84, 84))
    cv.ellipse(u(sx - 26), u(532), u(7), u(6), (150, 56, 56))
    # confetti bursting from his raised fist
    conf = [RED, TEAL, YELLOW, PINK, GREEN, PURPLE, BLUE, ORANGE]
    spots = [(0, -70), (46, -52), (-44, -46), (70, -8), (-66, -4),
             (30, -96), (-24, -92), (88, -44), (-88, -40), (12, -34)]
    for i, (ox, oy) in enumerate(spots):
        cxp, cyp = sx + 124 + ox, 482 + oy
        cv.poly([(u(cxp - 11), u(cyp)), (u(cxp + 11), u(cyp - 6)),
                 (u(cxp + 4), u(cyp + 12)), (u(cxp - 8), u(cyp + 8))],
                conf[i % len(conf)])

    # ---- grandchild front-left, shushing everyone ----
    gx, gy = 296, 796
    cv.rrect(u(gx - 52), u(gy + 44), u(106), u(96), u(30), YELLOW)
    cv.line(u(gx - 44), u(gy + 70), u(gx - 92), u(gy + 16), u(30), YELLOW)
    # open palm held up toward the grown-ups: stop, wait
    cv.circle(u(gx - 98), u(gy + 8), u(19), SKIN)
    for fx, fy in ((-14, -16), (-4, -21), (7, -19), (16, -12)):
        cv.line(u(gx - 98 + fx * 0.4), u(gy + 2),
                u(gx - 98 + fx), u(gy + 8 + fy), u(10), SKIN)
    # arm up to the lips
    cv.line(u(gx + 44), u(gy + 72), u(gx + 30), u(gy + 6), u(30), YELLOW)
    face(cv, gx, gy, 56)
    cv.ellipse(u(gx), u(gy - 42), u(58), u(34), (70, 48, 36))
    cv.circle(u(gx - 52), u(gy - 30), u(20), (70, 48, 36))
    cv.circle(u(gx + 52), u(gy - 30), u(20), (70, 48, 36))
    party_hat(cv, gx - 34, gy - 58, 66, 84, GREEN, tilt=-0.35)
    eye_open(cv, gx - 22, gy - 2, 10)
    eye_open(cv, gx + 22, gy - 2, 10)
    brow(cv, gx - 22, gy - 26, 32, lift=7)
    brow(cv, gx + 22, gy - 26, 32, lift=7)
    cheek(cv, gx - 36, gy + 24, 13)
    cheek(cv, gx + 36, gy + 24, 13)
    # one finger pressed vertically over pursed lips, dead centre:
    # shhh. The dark under-stroke keeps the finger readable
    # against the face at thumbnail size.
    cv.ellipse(u(gx - 12), u(gy + 34), u(10), u(10), (196, 84, 84))
    cv.ellipse(u(gx + 13), u(gy + 34), u(10), u(10), (196, 84, 84))
    cv.line(u(gx + 34), u(gy + 10), u(gx + 8), u(gy + 44), u(22), SKIN_DK)
    cv.line(u(gx + 2), u(gy + 48), u(gx), u(gy + 8), u(21), SKIN_DK)
    cv.line(u(gx + 2), u(gy + 46), u(gx), u(gy + 10), u(14), SKIN)
    cv.circle(u(gx + 10), u(gy + 46), u(15), SKIN)

    # ---- small dog front-right wearing a hat, sitting very still ----
    dogx, dogy = 728, 848
    cv.ellipse(u(dogx), u(dogy + 34), u(64), u(52), (214, 168, 116))
    cv.ellipse(u(dogx - 52), u(dogy + 66), u(30), u(20), (214, 168, 116))
    cv.ellipse(u(dogx + 52), u(dogy + 66), u(30), u(20), (214, 168, 116))
    cv.line(u(dogx + 58), u(dogy + 52), u(dogx + 104), u(dogy + 6),
            u(20), (214, 168, 116))
    cv.circle(u(dogx), u(dogy - 34), u(48), (228, 186, 134))
    cv.ellipse(u(dogx - 44), u(dogy - 30), u(18), u(38), (150, 104, 66))
    cv.ellipse(u(dogx + 44), u(dogy - 30), u(18), u(38), (150, 104, 66))
    cv.ellipse(u(dogx), u(dogy - 12), u(26), u(19), CREAM)
    cv.ellipse(u(dogx), u(dogy - 24), u(12), u(9), INK)
    # the dog has given up waiting and fallen asleep too, tongue
    # lolling out, its own small Z drifting up: the second joke
    cv.arc(u(dogx - 20), u(dogy - 52), u(11), u(8),
           math.pi * 0.08, math.pi * 0.92, u(6), INK)
    cv.arc(u(dogx + 20), u(dogy - 52), u(11), u(8),
           math.pi * 0.08, math.pi * 0.92, u(6), INK)
    party_hat(cv, dogx + 16, dogy - 74, 58, 72, BLUE, tilt=0.24)
    cv.arc(u(dogx), u(dogy + 2), u(18), u(12), 0, math.pi, u(6), RED)
    cv.ellipse(u(dogx + 10), u(dogy + 16), u(10), u(15), PINK)
    zx, zy, zs = dogx - 86, dogy - 104, 30
    cv.line(u(zx - zs / 2), u(zy - zs / 2), u(zx + zs / 2),
            u(zy - zs / 2), u(8), BLUE)
    cv.line(u(zx + zs / 2), u(zy - zs / 2), u(zx - zs / 2),
            u(zy + zs / 2), u(8), BLUE)
    cv.line(u(zx - zs / 2), u(zy + zs / 2), u(zx + zs / 2),
            u(zy + zs / 2), u(8), BLUE)

    # ---- loose confetti drifting over the whole scene ----
    drift = [(150, 300), (330, 250), (470, 210), (610, 250), (740, 300),
             (880, 250), (240, 380), (700, 420), (420, 320), (560, 160),
             (180, 700), (850, 700), (120, 820), (920, 820), (640, 620),
             (360, 640)]
    for i, (cxp, cyp) in enumerate(drift):
        cv.poly([(u(cxp - 10), u(cyp)), (u(cxp + 10), u(cyp - 5)),
                 (u(cxp + 3), u(cyp + 11)), (u(cxp - 7), u(cyp + 7))],
                conf[(i * 3) % len(conf)])



def png_bytes(cv):
    """Box-downsample 2x and encode a deterministic RGB PNG."""
    raw = bytearray()
    px = cv.px
    for y in range(OUT):
        raw.append(0)
        r0 = (2 * y) * W * 3
        r1 = (2 * y + 1) * W * 3
        for x in range(OUT):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            for ch in range(3):
                raw.append((px[i0 + ch] + px[i0 + 3 + ch] +
                            px[i1 + ch] + px[i1 + 3 + ch] + 2) // 4)

    def chunk(tag, data):
        body = tag + data
        return (struct.pack(">I", len(data)) + body +
                struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", OUT, OUT, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
            chunk(b"IEND", b""))


def main():
    cv = Canvas()
    draw(cv)
    data = png_bytes(cv)
    os.makedirs("/output", exist_ok=True)
    with open("/output/entry.png", "wb") as handle:
        handle.write(data)


if __name__ == "__main__":
    main()
