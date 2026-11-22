#!/usr/bin/env python3
"""Tower Defense — Ultimate Edition with Procedural Maps (PySide6)"""

import sys, math, random, json, time as _time
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QFrame, QGroupBox, QCheckBox
)
from PySide6.QtCore import Qt, QTimer, QPointF, QRectF, Signal
from PySide6.QtGui import (
    QPainter, QColor, QPen, QBrush, QFont, QRadialGradient, QPainterPath
)

# ═══════════════════════════════════════════════════════════════
# Constants
# ═══════════════════════════════════════════════════════════════
TILE = 40
COLS, ROWS = 20, 14
BW, BH = COLS * TILE, ROWS * TILE
SAVE_FILE = "td_save.json"

TOWERS = {
    "basic":  dict(name="Arrow",  cost=50,  dmg=25,  rng=120, rate=1.0,
                   color="#3498db", pc="#5dade2", ps=350, splash=0,
                   slow=0, slow_d=0, psn=0, psn_d=0, desc="Balanced tower"),
    "sniper": dict(name="Sniper", cost=100, dmg=90,  rng=250, rate=0.35,
                   color="#8e44ad", pc="#bb6bd9", ps=700, splash=0,
                   slow=0, slow_d=0, psn=0, psn_d=0, desc="Long range, high dmg"),
    "rapid":  dict(name="Rapid",  cost=75,  dmg=8,   rng=100, rate=6.0,
                   color="#27ae60", pc="#58d68d", ps=450, splash=0,
                   slow=0, slow_d=0, psn=0, psn_d=0, desc="Very fast attacks"),
    "cannon": dict(name="Cannon", cost=125, dmg=45,  rng=130, rate=0.55,
                   color="#e67e22", pc="#f0b27a", ps=220, splash=65,
                   slow=0, slow_d=0, psn=0, psn_d=0, desc="Area splash damage"),
    "frost":  dict(name="Frost",  cost=80,  dmg=10,  rng=110, rate=1.2,
                   color="#00bcd4", pc="#4dd0e1", ps=300, splash=0,
                   slow=0.5, slow_d=2.0, psn=0, psn_d=0, desc="Slows enemies 50%"),
    "poison": dict(name="Poison", cost=90,  dmg=12,  rng=100, rate=1.5,
                   color="#c0ca33", pc="#d4e157", ps=280, splash=0,
                   slow=0, slow_d=0, psn=18, psn_d=3.0, desc="Damage over time"),
}

ENEMIES = {
    "basic":  dict(hp=100,  spd=55,  rwd=10,  col="#e74c3c", r=10, heal=0,  lbl="Basic"),
    "fast":   dict(hp=60,   spd=110, rwd=15,  col="#f1c40f", r=7,  heal=0,  lbl="Fast"),
    "tank":   dict(hp=400,  spd=30,  rwd=30,  col="#9b59b6", r=14, heal=0,  lbl="Tank"),
    "boss":   dict(hp=2000, spd=22,  rwd=150, col="#c0392b", r=18, heal=0,  lbl="Boss"),
    "healer": dict(hp=150,  spd=40,  rwd=25,  col="#2ecc71", r=11, heal=25, lbl="Healer"),
}

WAVES = [
    [("basic", 8, 1.0)],
    [("basic", 12, 0.8), ("fast", 4, 0.5)],
    [("fast", 12, 0.35), ("basic", 8, 0.7)],
    [("tank", 4, 2.0), ("basic", 10, 0.6)],
    [("fast", 15, 0.25), ("tank", 5, 1.5), ("healer", 2, 2.0)],
    [("basic", 12, 0.5), ("tank", 6, 1.0), ("fast", 10, 0.25), ("healer", 3, 1.5)],
    [("boss", 1, 1.0), ("tank", 8, 0.8), ("healer", 4, 1.0), ("fast", 12, 0.2)],
    [("boss", 2, 3.0), ("tank", 10, 0.7), ("healer", 5, 0.8), ("fast", 18, 0.15)],
    [("boss", 3, 2.0), ("tank", 15, 0.5), ("healer", 6, 0.6), ("fast", 22, 0.12)],
    [("boss", 5, 1.5), ("tank", 18, 0.4), ("healer", 8, 0.5), ("fast", 30, 0.1)],
]

DIFFICULTIES = {
    "Easy":   dict(gold=300, lives=30, hp_m=0.8,  gld_m=1.2, lbl="Chill mode"),
    "Normal": dict(gold=200, lives=20, hp_m=1.0,  gld_m=1.0, lbl="Standard"),
    "Hard":   dict(gold=150, lives=10, hp_m=1.35, gld_m=0.8, lbl="No mercy"),
}

T_MODES = ["first", "last", "strong", "weak"]
T_LABELS = {"first": "First ▸", "last": "Last ◂", "strong": "Strong ★", "weak": "Weak ☆"}
T_SYMS = {"first": "▸", "last": "◂", "strong": "★", "weak": "☆"}

ABILITY_DMG, ABILITY_R, ABILITY_CD, ABILITY_COST = 150, 80, 20.0, 75


def g2p(gx, gy):
    return gx * TILE + TILE // 2, gy * TILE + TILE // 2


# ═══════════════════════════════════════════════════════════════
# Map Generator
# ═══════════════════════════════════════════════════════════════
class MapGen:
    GRASS, FOREST, ROCK, WATER, PATH = 0, 1, 2, 3, 4
    T_COL = {1: QColor(20, 80, 20), 2: QColor(75, 75, 75), 3: QColor(21, 101, 192)}

    def __init__(self, cols, rows, seed=None):
        self.C, self.R = cols, rows
        self.rng = random.Random(seed)

    def generate(self):
        for _ in range(200):
            wps = self._waypoints()
            pc = self._cells(wps)
            if len(pc) >= 35:
                ter = self._terrain(pc)
                return wps, ter, pc
        return self._default()

    def _default(self):
        wps = [(-1, 2), (5, 2), (5, 6), (14, 6), (14, 2), (19, 2), (19, 11), (10, 11), (10, ROWS)]
        pc = self._cells(wps)
        ter = [[self.GRASS] * self.C for _ in range(self.R)]
        for cx, cy in pc:
            ter[cy][cx] = self.PATH
        return wps, ter, pc

    def _waypoints(self):
        wps = []
        sy = self.rng.randint(1, max(1, self.R // 3))
        wps.append((-1, sy))
        y, right = sy, True
        for _ in range(25):
            if right:
                lo, hi = max(wps[-1][0] + 3, 0), self.C - 2
            else:
                lo, hi = 1, min(wps[-1][0] - 3, self.C - 2)
            if lo > hi:
                break
            x = self.rng.randint(lo, hi)
            wps.append((x, y))
            space = self.R - 1 - y
            if space <= 2:
                break
            dn = self.rng.randint(3, min(space - 1, 6))
            y += dn
            wps.append((x, y))
            right = not right
        wps.append((wps[-1][0], self.R))
        return wps

    def _cells(self, wps):
        s = set()
        for i in range(len(wps) - 1):
            x1, y1 = wps[i]; x2, y2 = wps[i + 1]
            if x1 == x2:
                for yy in range(min(y1, y2), max(y1, y2) + 1):
                    if 0 <= x1 < self.C and 0 <= yy < self.R:
                        s.add((x1, yy))
            else:
                for xx in range(min(x1, x2), max(x1, x2) + 1):
                    if 0 <= xx < self.C and 0 <= y1 < self.R:
                        s.add((xx, y1))
        return s

    def _terrain(self, pc):
        t = [[self.GRASS] * self.C for _ in range(self.R)]
        for cx, cy in pc:
            t[cy][cx] = self.PATH
        for _ in range(self.rng.randint(6, 12)):
            cx, cy = self.rng.randint(0, self.C - 1), self.rng.randint(0, self.R - 1)
            if (cx, cy) not in pc and t[cy][cx] == self.GRASS:
                for dx in range(-1, 2):
                    for dy in range(-1, 2):
                        nx, ny = cx + dx, cy + dy
                        if (0 <= nx < self.C and 0 <= ny < self.R
                                and (nx, ny) not in pc and t[ny][nx] == self.GRASS
                                and self.rng.random() < 0.55):
                            t[ny][nx] = self.FOREST
        for _ in range(self.rng.randint(4, 8)):
            cx, cy = self.rng.randint(0, self.C - 1), self.rng.randint(0, self.R - 1)
            if (cx, cy) not in pc and t[cy][cx] == self.GRASS:
                t[cy][cx] = self.ROCK
                for dx, dy in [(1, 0), (0, 1), (1, 1), (-1, 0), (0, -1)]:
                    nx, ny = cx + dx, cy + dy
                    if (0 <= nx < self.C and 0 <= ny < self.R
                            and (nx, ny) not in pc and t[ny][nx] == self.GRASS
                            and self.rng.random() < 0.35):
                        t[ny][nx] = self.ROCK
        for _ in range(self.rng.randint(2, 4)):
            cx, cy = self.rng.randint(1, self.C - 2), self.rng.randint(1, self.R - 2)
            if (cx, cy) not in pc and t[cy][cx] == self.GRASS:
                t[cy][cx] = self.WATER
                for dx in range(-1, 2):
                    for dy in range(-1, 2):
                        nx, ny = cx + dx, cy + dy
                        if (0 <= nx < self.C and 0 <= ny < self.R
                                and (nx, ny) not in pc and t[ny][nx] == self.GRASS
                                and self.rng.random() < 0.65):
                            t[ny][nx] = self.WATER
        return t


# ═══════════════════════════════════════════════════════════════
# Game Objects
# ═══════════════════════════════════════════════════════════════
class SEffect:
    __slots__ = ("tp", "val", "dur", "tl")
    def __init__(self, tp, val, dur):
        self.tp, self.val, self.dur, self.tl = tp, val, dur, dur
    def tick(self, dt):
        self.tl -= dt; return self.tl > 0
    @property
    def ratio(self):
        return max(0.0, self.tl / self.dur)


class Particle:
    __slots__ = ("x", "y", "vx", "vy", "col", "sz", "life", "tl", "g", "alive")
    def __init__(self, x, y, vx, vy, col, sz, life, g=0):
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.col, self.sz, self.life, self.tl, self.g = col, sz, life, life, g
        self.alive = True
    def tick(self, dt):
        self.tl -= dt
        if self.tl <= 0:
            self.alive = False; return
        self.vy += self.g * dt; self.x += self.vx * dt; self.y += self.vy * dt
    @property
    def alpha(self):
        return max(0.0, self.tl / self.life)


class FText:
    __slots__ = ("x", "y", "txt", "col", "sz", "dur", "tl", "alive")
    def __init__(self, x, y, txt, col, sz=12, dur=0.8):
        self.x, self.y, self.txt, self.col = x, y, txt, col
        self.sz, self.dur, self.tl, self.alive = sz, dur, dur, True
    def tick(self, dt):
        self.tl -= dt; self.y -= 35 * dt
        if self.tl <= 0: self.alive = False
    @property
    def alpha(self):
        return max(0.0, self.tl / self.dur)


class Enemy:
    def __init__(self, etype, ppx, hp_m=1.0, gld_m=1.0):
        d = ENEMIES[etype]
        self.type, self.ppx = etype, ppx
        self.max_hp = d["hp"] * hp_m; self.hp = self.max_hp
        self.speed = d["spd"]; self.reward = int(d["rwd"] * gld_m)
        self.color = QColor(d["col"]); self.radius = d["r"]
        self.is_healer = d["heal"] > 0
        self.heal_r = 80 if self.is_healer else 0
        self.heal_amt = d["heal"] if self.is_healer else 0
        self.heal_cd = 2.0 if self.is_healer else 0
        self.heal_t = self.heal_cd; self.heal_flash = 0.0
        self.x, self.y = float(ppx[0][0]), float(ppx[0][1])
        self.wi = 1; self.alive = True; self.reached_end = False; self.rewarded = False
        self.fx: list[SEffect] = []

    def eff_speed(self):
        s = self.speed
        for se in self.fx:
            if se.tp == "slow": s *= (1.0 - se.val)
        return max(s, 5)

    def tick(self, dt, all_e=None):
        if not self.alive or self.reached_end: return
        self.fx = [s for s in self.fx if s.tick(dt)]
        for s in self.fx:
            if s.tp == "poison":
                self.hp -= s.val * dt
                if self.hp <= 0: self.alive = False; return
        if self.is_healer and all_e is not None:
            self.heal_t -= dt; self.heal_flash = max(0, self.heal_flash - dt)
            if self.heal_t <= 0:
                self.heal_t = self.heal_cd; self.heal_flash = 0.5
                for e in all_e:
                    if e is not self and e.alive and not e.reached_end:
                        if math.hypot(e.x - self.x, e.y - self.y) <= self.heal_r:
                            e.hp = min(e.max_hp, e.hp + self.heal_amt)
        if self.wi >= len(self.ppx): self.reached_end = True; return
        tx, ty = self.ppx[self.wi]
        dx, dy = tx - self.x, ty - self.y; dist = math.hypot(dx, dy)
        mv = self.eff_speed() * dt
        if dist <= mv:
            self.x, self.y = float(tx), float(ty); self.wi += 1
        else:
            self.x += dx / dist * mv; self.y += dy / dist * mv

    def progress(self):
        if self.wi >= len(self.ppx): return 1.0
        base = self.wi / len(self.ppx)
        tx, ty = self.ppx[self.wi]
        rem = math.hypot(tx - self.x, ty - self.y)
        seg = 1
        if self.wi > 0:
            px, py = self.ppx[self.wi - 1]
            seg = math.hypot(tx - px, ty - py)
        frac = max(0, 1.0 - rem / seg) if seg > 0 else 1.0
        return base + frac / len(self.ppx)


class Tower:
    def __init__(self, tt, gx, gy, forest=False):
        d = TOWERS[tt]
        self.type, self.gx, self.gy = tt, gx, gy
        self.px, self.py = g2p(gx, gy)
        self.level, self.invested = 1, d["cost"]
        self.b_dmg, self.b_rng, self.rate = d["dmg"], d["rng"], d["rate"]
        self.color, self.pcol = QColor(d["color"]), QColor(d["pc"])
        self.pspd, self.splash = d["ps"], d["splash"]
        self.b_slow, self.b_sd = d["slow"], d["slow_d"]
        self.b_psn, self.b_pd = d["psn"], d["psn_d"]
        self.cd, self.angle = 0.0, 0.0
        self.tmode = "first"; self.forest = forest
        self.tdmg, self.tkills = 0.0, 0

    @property
    def dmg(self): return self.b_dmg * (1 + 0.5 * (self.level - 1))
    @property
    def rng(self): return self.b_rng * (1 + 0.15 * (self.level - 1)) * (1.15 if self.forest else 1.0)
    @property
    def slow(self): return self.b_slow * (1 + 0.1 * (self.level - 1))
    @property
    def sdur(self): return self.b_sd * (1 + 0.2 * (self.level - 1))
    @property
    def psn(self): return self.b_psn * (1 + 0.3 * (self.level - 1))
    @property
    def pdur(self): return self.b_pd * (1 + 0.2 * (self.level - 1))
    @property
    def up_cost(self): return 0 if self.level >= 3 else int(TOWERS[self.type]["cost"] * 0.6 * self.level)
    @property
    def sell_val(self): return int(self.invested * 0.6)

    def find_target(self, enemies):
        ir = [e for e in enemies if e.alive and not e.reached_end
              and math.hypot(e.x - self.px, e.y - self.py) <= self.rng]
        if not ir: return None
        if self.tmode == "first": return max(ir, key=lambda e: e.progress())
        if self.tmode == "last": return min(ir, key=lambda e: e.progress())
        if self.tmode == "strong": return max(ir, key=lambda e: e.max_hp)
        return min(ir, key=lambda e: e.hp)

    def tick(self, dt, enemies, projs):
        self.cd -= dt
        if self.cd > 0: return
        t = self.find_target(enemies)
        if t is None: return
        self.cd = 1.0 / self.rate
        self.angle = math.atan2(t.y - self.py, t.x - self.px)
        projs.append(Proj(self.px, self.py, t, self.dmg, self.pspd, self.splash,
                          self.pcol, self.slow, self.sdur, self.psn, self.pdur, self))


class Proj:
    def __init__(self, x, y, tgt, dmg, spd, spl, col, sl=0, sd=0, ps=0, pd=0, tw=None):
        self.x, self.y, self.tgt = float(x), float(y), tgt
        self.dmg, self.spd, self.spl, self.col = dmg, spd, spl, col
        self.sl, self.sd, self.ps, self.pd, self.tw = sl, sd, ps, pd, tw
        self.alive = True; self.trail: list[tuple[float, float]] = []

    def tick(self, dt, enemies, efx, parts, txts):
        if not self.alive: return
        if not self.tgt.alive or self.tgt.reached_end: self.alive = False; return
        self.trail.append((self.x, self.y))
        if len(self.trail) > 6: self.trail.pop(0)
        dx, dy = self.tgt.x - self.x, self.tgt.y - self.y
        d = math.hypot(dx, dy); mv = self.spd * dt
        if d <= mv + self.tgt.radius:
            self._hit(enemies, efx, parts, txts)
        else:
            self.x += dx / d * mv; self.y += dy / d * mv

    def _apply_se(self, e):
        if self.sl > 0:
            ex = [s for s in e.fx if s.tp == "slow"]
            if ex:
                if self.sl > ex[0].val: ex[0].val = self.sl; ex[0].tl = self.sd
            else: e.fx.append(SEffect("slow", self.sl, self.sd))
        if self.ps > 0:
            ex = [s for s in e.fx if s.tp == "poison"]
            if ex:
                if self.ps > ex[0].val: ex[0].val = self.ps; ex[0].tl = self.pd
            else: e.fx.append(SEffect("poison", self.ps, self.pd))

    def _hit(self, enemies, efx, parts, txts):
        self.alive = False
        if self.spl > 0:
            for e in enemies:
                if not e.alive or e.reached_end: continue
                d = math.hypot(e.x - self.tgt.x, e.y - self.tgt.y)
                if d <= self.spl:
                    dm = self.dmg * (1.0 - (d / self.spl) * 0.5)
                    e.hp -= dm
                    if self.tw: self.tw.tdmg += dm
                    txts.append(FText(e.x + random.uniform(-5, 5), e.y - e.radius - 5,
                                      f"-{dm:.0f}", QColor(255, 200, 50), 10, 0.6))
                    self._apply_se(e)
                    if e.hp <= 0:
                        e.alive = False
                        if self.tw: self.tw.tkills += 1
            efx.append(EFX(self.tgt.x, self.tgt.y, self.spl, QColor(255, 150, 0, 120)))
            for _ in range(14):
                a = random.uniform(0, 6.283); s = random.uniform(40, 160)
                parts.append(Particle(self.tgt.x, self.tgt.y, math.cos(a) * s,
                                      math.sin(a) * s,
                                      QColor(255, random.randint(80, 200), 0),
                                      random.uniform(2, 5), random.uniform(0.3, 0.7), 120))
        else:
            self.tgt.hp -= self.dmg
            if self.tw: self.tw.tdmg += self.dmg
            txts.append(FText(self.tgt.x, self.tgt.y - self.tgt.radius - 5,
                              f"-{self.dmg:.0f}", QColor(255, 255, 255), 11, 0.6))
            self._apply_se(self.tgt)
            if self.tgt.hp <= 0:
                self.tgt.alive = False
                if self.tw: self.tw.tkills += 1


class EFX:
    __slots__ = ("x", "y", "r", "col", "dur", "t", "alive")
    def __init__(self, x, y, r, col, dur=0.4):
        self.x, self.y, self.r, self.col = x, y, r, col
        self.dur, self.t, self.alive = dur, dur, True
    def tick(self, dt):
        self.t -= dt
        if self.t <= 0: self.alive = False


# ═══════════════════════════════════════════════════════════════
# Start Screen
# ═══════════════════════════════════════════════════════════════
class StartScreen(QWidget):
    sig_start = Signal(str, int)

    def __init__(self):
        super().__init__()
        self.setFixedSize(BW + 230, BH)
        self._sel = "Normal"
        self._seed = random.randint(0, 999999)
        self._gen_map()
        self._btns: dict[str, QRectF] = {}

    def _gen_map(self):
        mg = MapGen(COLS, ROWS, self._seed)
        self._wps, self._ter, self._pc = mg.generate()
        self._ppx = [g2p(x, y) if x >= 0 else (0, y * TILE + TILE // 2) for x, y in self._wps]
        self._rng = random.Random(self._seed + 1)
        self._grass = [[QColor(28 + self._rng.randint(0, 8), 55 + self._rng.randint(0, 25),
                                18 + self._rng.randint(0, 8)) for _ in range(COLS)]
                       for _ in range(ROWS)]

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor(25, 35, 45))
        # Title
        p.setPen(QColor(255, 255, 255)); p.setFont(QFont("Arial", 40, QFont.Bold))
        p.drawText(QRectF(0, 25, BW + 230, 55), Qt.AlignCenter, "TOWER DEFENSE")
        p.setFont(QFont("Arial", 13)); p.setPen(QColor(130, 150, 170))
        p.drawText(QRectF(0, 75, BW + 230, 22), Qt.AlignCenter,
                   "Ultimate Edition  —  Procedural Maps  —  PySide6")
        # Map preview
        mx0, my0 = 55, 105
        sc = 0.48
        pw, ph = int(BW * sc), int(BH * sc)
        p.setPen(QPen(QColor(80, 90, 100), 2)); p.setBrush(QColor(35, 45, 55))
        p.drawRoundedRect(mx0 - 4, my0 - 4, pw + 8, ph + 8, 6, 6)
        p.save(); p.translate(mx0, my0); p.scale(sc, sc)
        for r in range(ROWS):
            for c in range(COLS):
                t = self._ter[r][c]
                if t == MapGen.PATH:
                    p.fillRect(c * TILE, r * TILE, TILE, TILE, QColor(140, 115, 85))
                elif t == MapGen.FOREST:
                    p.fillRect(c * TILE, r * TILE, TILE, TILE, QColor(20, 80, 20))
                elif t == MapGen.ROCK:
                    p.fillRect(c * TILE, r * TILE, TILE, TILE, QColor(75, 75, 75))
                elif t == MapGen.WATER:
                    p.fillRect(c * TILE, r * TILE, TILE, TILE, QColor(21, 101, 192))
                else:
                    p.fillRect(c * TILE, r * TILE, TILE, TILE, self._grass[r][c])
        p.setPen(QPen(QColor(200, 180, 140, 180), max(1, int(6 / sc)), Qt.SolidLine,
                       Qt.RoundCap, Qt.RoundJoin))
        path = QPainterPath()
        path.moveTo(self._ppx[0][0], self._ppx[0][1])
        for px, py in self._ppx[1:]:
            path.lineTo(px, py)
        p.drawPath(path)
        p.restore()
        # Path info
        p.setFont(QFont("Arial", 10)); p.setPen(QColor(150, 160, 170))
        p.drawText(QRectF(mx0, my0 + ph + 6, pw, 18), Qt.AlignLeft,
                   f"Path length: {len(self._pc)} tiles  |  Seed: {self._seed}")
        # New Map button
        nbx, nby = mx0, my0 + ph + 28
        self._btns["newmap"] = QRectF(nbx, nby, 120, 32)
        p.setPen(QPen(QColor(100, 110, 120), 1)); p.setBrush(QColor(55, 65, 75))
        p.drawRoundedRect(nbx, nby, 120, 32, 5, 5)
        p.setPen(QColor(220, 220, 220)); p.setFont(QFont("Arial", 11))
        p.drawText(QRectF(nbx, nby, 120, 32), Qt.AlignCenter, "🎲 New Map")
        # Right side - Difficulty
        rx = mx0 + pw + 30
        p.setFont(QFont("Arial", 17, QFont.Bold)); p.setPen(QColor(200, 210, 220))
        p.drawText(QRectF(rx, 110, 200, 28), Qt.AlignLeft, "Difficulty")
        dcols = {"Easy": "#27ae60", "Normal": "#2980b9", "Hard": "#c0392b"}
        by = 148; bw, bh = 130, 38
        for i, (d, s) in enumerate(DIFFICULTIES.items()):
            x = rx; y = by + i * 46
            sel = d == self._sel
            p.setPen(QPen(QColor(255, 255, 255, 200 if sel else 60), 2 if sel else 1))
            p.setBrush(QColor(dcols[d]) if sel else QColor(50, 58, 68))
            p.drawRoundedRect(x, y, bw, bh, 6, 6)
            p.setPen(QColor(255, 255, 255)); p.setFont(QFont("Arial", 13, QFont.Bold))
            p.drawText(QRectF(x, y + 1, bw, 20), Qt.AlignCenter, d)
            p.setFont(QFont("Arial", 9)); p.setPen(QColor(200, 200, 200))
            p.drawText(QRectF(x, y + 20, bw, 18), Qt.AlignCenter,
                       f"Gold:{s['gold']} Lives:{s['lives']} {s['lbl']}")
            self._btns[d] = QRectF(x, y, bw, bh)
        # Features
        fy = 310
        p.setFont(QFont("Arial", 12, QFont.Bold)); p.setPen(QColor(52, 152, 219))
        p.drawText(QRectF(rx, fy, 200, 22), Qt.AlignLeft, "Features:")
        feats = [
            "❄️ Frost & ☠️ Poison towers",
            "💚 Healer enemies",
            "🔥 Combo gold bonus",
            "🎯 4 targeting modes [T]",
            "⚡ Lightning Strike ability",
            "🗺️ Procedural map gen",
            "🌲 Forest/rock/water terrain",
            "💾 Save & Load game",
            "📊 End-game statistics",
        ]
        p.setFont(QFont("Arial", 10)); p.setPen(QColor(160, 175, 190))
        for i, f in enumerate(feats):
            p.drawText(QRectF(rx, fy + 24 + i * 20, 220, 20), Qt.AlignLeft, f)
        # Controls
        p.setFont(QFont("Arial", 9)); p.setPen(QColor(100, 115, 130))
        p.drawText(QRectF(30, BH - 85, BW + 170, 16), Qt.AlignLeft,
                   "Keys: 1-6=Towers  Space=Wave  U=Upgrade  S=Sell  T=Target  Esc=Cancel  L=Lightning")
        # Start button
        sx = (BW + 230) // 2 - 110; sy = BH - 60; sw, sh = 220, 48
        grad = QRadialGradient(sx + sw / 2, sy + sh / 2, sw * 0.6)
        grad.setColorAt(0, QColor(56, 224, 133)); grad.setColorAt(1, QColor(39, 174, 96))
        p.setPen(QPen(QColor(255, 255, 255, 80), 2)); p.setBrush(grad)
        p.drawRoundedRect(sx, sy, sw, sh, 10, 10)
        p.setPen(QColor(255, 255, 255)); p.setFont(QFont("Arial", 20, QFont.Bold))
        p.drawText(QRectF(sx, sy, sw, sh), Qt.AlignCenter, "START GAME")
        self._btns["start"] = QRectF(sx, sy, sw, sh)
        p.end()

    def mousePressEvent(self, e):
        pos = e.position()
        for d in DIFFICULTIES:
            if d in self._btns and self._btns[d].contains(pos):
                self._sel = d; self.update(); return
        if "newmap" in self._btns and self._btns["newmap"].contains(pos):
            self._seed = random.randint(0, 999999); self._gen_map(); self.update(); return
        if "start" in self._btns and self._btns["start"].contains(pos):
            self.sig_start.emit(self._sel, self._seed)


# ═══════════════════════════════════════════════════════════════
# Game Board
# ═══════════════════════════════════════════════════════════════
class GameBoard(QWidget):
    sig_tsel = Signal(object); sig_gold = Signal(int); sig_lives = Signal(int)
    sig_wave = Signal(int, int); sig_over = Signal(bool)
    sig_wactive = Signal(bool); sig_stats = Signal(dict)
    sig_ability = Signal(float, float)

    def __init__(self):
        super().__init__()
        self.setFixedSize(BW, BH)
        self.setMouseTracking(True); self.setFocusPolicy(Qt.StrongFocus)
        self._tmr = QTimer(self); self._tmr.timeout.connect(self._tick); self._tmr.start(16)

    def init_game(self, diff, seed):
        d = DIFFICULTIES[diff]
        mg = MapGen(COLS, ROWS, seed)
        self._wps, self._ter, self._pc = mg.generate()
        self._ppx = [g2p(x, y) if x >= 0 else (0, y * TILE + TILE // 2) for x, y in self._wps]
        rng = random.Random(seed + 1)
        self._grass = [[QColor(28 + rng.randint(0, 8), 55 + rng.randint(0, 25),
                                18 + rng.randint(0, 8)) for _ in range(COLS)]
                       for _ in range(ROWS)]
        self.gold, self.lives = d["gold"], d["lives"]
        self._hp_m, self._gld_m = d["hp_m"], d["gld_m"]
        self.wn, self.spd = 0, 1
        self.wave_on, self.ended, self.auto_w = False, False, False
        self.enemies, self.towers, self.projs = [], [], []
        self.efx, self.parts, self.ftxts = [], [], []
        self.sq, self.st = [], 0.0
        self.sel_type, self.hover, self.sel_tw = None, None, None
        self.combo, self.combo_t, self.max_combo = 0, 0.0, 0
        self.ability_cd, self.ability_tgt = 0.0, False
        self.stats = dict(kills=0, dmg=0.0, gold_e=0, tb=0, ts=0, time=0.0)
        self._t0 = _time.time(); self._seed = seed
        self.sig_gold.emit(self.gold); self.sig_lives.emit(self.lives)
        self.sig_wave.emit(1, len(WAVES)); self.sig_tsel.emit(None)
        self.sig_over.emit(False); self.sig_wactive.emit(False); self.sig_stats.emit(self.stats)
        self.update()

    def start_wave(self):
        if self.wave_on or self.ended or self.wn >= len(WAVES): return
        self.wave_on = True; self.sig_wactive.emit(True); self.sq = []
        hm = self._hp_m * (1.0 + self.wn * 0.18)
        for et, cn, iv in WAVES[self.wn]:
            for _ in range(cn):
                self.sq.append((et, iv, hm, self._gld_m))
        self.st = 0.5; self.sig_wave.emit(self.wn + 1, len(WAVES))

    def _tick(self):
        if self.ended: self.update(); return
        dt = 0.016 * self.spd
        if self.ability_cd > 0: self.ability_cd -= dt
        if self.sq:
            self.st -= dt
            if self.st <= 0:
                et, iv, hm, gm = self.sq.pop(0)
                self.enemies.append(Enemy(et, self._ppx, hm, gm)); self.st = iv
        if self.combo > 0:
            self.combo_t -= dt
            if self.combo_t <= 0: self.combo = 0
        for e in self.enemies:
            e.tick(dt, self.enemies)
            if e.reached_end and e.alive:
                e.alive = False; self.lives -= 1; self.sig_lives.emit(self.lives)
                if self.lives <= 0:
                    self.ended = True; self.stats["time"] = _time.time() - self._t0
                    self.sig_over.emit(False); self.sig_stats.emit(self.stats)
        for t in self.towers: t.tick(dt, self.enemies, self.projs)
        for pr in self.projs: pr.tick(dt, self.enemies, self.efx, self.parts, self.ftxts)
        for f in self.efx: f.tick(dt)
        for pa in self.parts: pa.tick(dt)
        for tx in self.ftxts: tx.tick(dt)
        for e in self.enemies:
            if not e.alive and not e.reached_end and not e.rewarded:
                e.rewarded = True; self.combo += 1; self.combo_t = 2.0
                self.max_combo = max(self.max_combo, self.combo)
                cm = 1.0 + min(self.combo - 1, 6) * 0.15
                rw = int(e.reward * cm); self.gold += rw
                self.stats["kills"] += 1; self.stats["gold_e"] += rw; self.stats["dmg"] += e.max_hp
                self.sig_gold.emit(self.gold)
                for _ in range(10):
                    a = random.uniform(0, 6.283); s = random.uniform(30, 120)
                    self.parts.append(Particle(e.x, e.y, math.cos(a) * s, math.sin(a) * s,
                                              e.color, random.uniform(2, 4),
                                              random.uniform(0.3, 0.6), 80))
                self.ftxts.append(FText(e.x, e.y - e.radius - 14, f"+{rw}",
                                        QColor(255, 215, 0), 13, 1.0))
                if self.combo >= 3:
                    self.ftxts.append(FText(e.x + 20, e.y - e.radius - 28,
                                            f"x{cm:.2f} COMBO!", QColor(255, 80, 255), 11, 0.9))
        self.enemies = [e for e in self.enemies if e.alive and not e.reached_end]
        self.projs = [p for p in self.projs if p.alive]
        self.efx = [f for f in self.efx if f.alive]
        self.parts = [p for p in self.parts if p.alive]
        self.ftxts = [t for t in self.ftxts if t.alive]
        if self.wave_on and not self.sq and not self.enemies:
            self.wave_on = False; self.sig_wactive.emit(False); self.wn += 1
            if self.wn >= len(WAVES):
                self.ended = True; self.stats["time"] = _time.time() - self._t0
                self.sig_over.emit(True); self.sig_stats.emit(self.stats)
            else:
                bonus = int((25 + self.wn * 5) * self._gld_m)
                self.gold += bonus; self.stats["gold_e"] += bonus
                self.sig_gold.emit(self.gold)
                self.sig_wave.emit(self.wn + 1, len(WAVES))
                if self.auto_w: QTimer.singleShot(800, self.start_wave)
        self.update()

    def can_place(self, gx, gy):
        if not (0 <= gx < COLS and 0 <= gy < ROWS): return False
        if (gx, gy) in self._pc: return False
        if self._ter[gy][gx] in (MapGen.ROCK, MapGen.WATER): return False
        return not any(t.gx == gx and t.gy == gy for t in self.towers)

    def place(self, gx, gy, tt):
        cost = TOWERS[tt]["cost"]
        if self.gold < cost or not self.can_place(gx, gy): return False
        self.gold -= cost; self.stats["tb"] += 1; self.sig_gold.emit(self.gold)
        forest = self._ter[gy][gx] == MapGen.FOREST
        self.towers.append(Tower(tt, gx, gy, forest)); return True

    def upgrade(self, t):
        c = t.up_cost
        if c == 0 or self.gold < c: return False
        self.gold -= c; t.invested += c; t.level += 1
        self.sig_gold.emit(self.gold); self.sig_tsel.emit(t)
        for _ in range(8):
            a = random.uniform(0, 6.283)
            self.parts.append(Particle(t.px, t.py, math.cos(a) * 60, math.sin(a) * 60,
                                       QColor(255, 215, 0), 3, 0.5))
        return True

    def sell(self, t):
        self.gold += t.sell_val; self.stats["ts"] += 1; self.sig_gold.emit(self.gold)
        self.towers.remove(t); self.sel_tw = None; self.sig_tsel.emit(None)

    def do_ability(self, ax, ay):
        if self.ability_cd > 0 or self.gold < ABILITY_COST or self.ended: return False
        self.gold -= ABILITY_COST; self.ability_cd = ABILITY_CD; self.ability_tgt = False
        self.sig_gold.emit(self.gold)
        for e in self.enemies:
            if not e.alive or e.reached_end: continue
            if math.hypot(e.x - ax, e.y - ay) <= ABILITY_R:
                e.hp -= ABILITY_DMG
                if e.hp <= 0: e.alive = False
        self.efx.append(EFX(ax, ay, ABILITY_R, QColor(100, 200, 255, 180), 0.6))
        for _ in range(25):
            a = random.uniform(0, 6.283); s = random.uniform(50, 200)
            self.parts.append(Particle(ax, ay, math.cos(a) * s, math.sin(a) * s,
                                       QColor(100, 180, 255), random.uniform(2, 5),
                                       random.uniform(0.4, 0.8), 60))
        self.ftxts.append(FText(ax, ay - 20, f"⚡ {ABILITY_DMG}", QColor(100, 200, 255), 14, 0.8))
        return True

    def get_save_data(self):
        return {
            "seed": self._seed, "gold": self.gold, "lives": self.lives,
            "wn": self.wn, "auto": self.auto_w,
            "towers": [{"t": t.type, "gx": t.gx, "gy": t.gy, "lv": t.level,
                         "tm": t.tmode, "inv": t.invested, "td": t.tdmg, "tk": t.tkills}
                        for t in self.towers],
            "stats": self.stats, "time": _time.time() - self._t0
        }

    def load_save(self, data):
        self.init_game("Normal", data["seed"])
        self.gold = data["gold"]; self.lives = data["lives"]
        self.wn = data["wn"]; self.auto_w = data.get("auto", False)
        for td in data["towers"]:
            forest = self._ter[td["gy"]][td["gx"]] == MapGen.FOREST
            t = Tower(td["t"], td["gx"], td["gy"], forest)
            t.level = td["lv"]; t.tmode = td["tm"]
            t.invested = td["inv"]; t.tdmg = td["td"]; t.tkills = td["tk"]
            self.towers.append(t)
        self.stats.update(data.get("stats", {}))
        self.sig_gold.emit(self.gold); self.sig_lives.emit(self.lives)
        self.sig_wave.emit(self.wn + 1, len(WAVES)); self.sig_stats.emit(self.stats)
        self.update()

    # ── Events ──────────────────────────────────────────────
    def mouseMoveEvent(self, e):
        gx, gy = int(e.position().x()) // TILE, int(e.position().y()) // TILE
        self.hover = (gx, gy) if 0 <= gx < COLS and 0 <= gy < ROWS else None
        self.update()

    def mousePressEvent(self, e):
        if self.ended: return
        if e.button() == Qt.RightButton:
            self.sel_type = None; self.sel_tw = None; self.ability_tgt = False
            self.sig_tsel.emit(None); self.update(); return
        if e.button() != Qt.LeftButton: return
        gx, gy = int(e.position().x()) // TILE, int(e.position().y()) // TILE
        if self.ability_tgt:
            px, py = g2p(gx, gy) if 0 <= gx < COLS and 0 <= gy < ROWS else (
                max(0, min(e.position().x(), BW)), max(0, min(e.position().y(), BH)))
            self.do_ability(px, py); self.update(); return
        for t in self.towers:
            if t.gx == gx and t.gy == gy:
                self.sel_tw = t; self.sel_type = None
                self.sig_tsel.emit(t); self.update(); return
        if self.sel_type and self.place(gx, gy, self.sel_type):
            self.update(); return
        self.sel_tw = None; self.sig_tsel.emit(None); self.update()

    def keyPressEvent(self, e):
        k = e.key()
        if k == Qt.Key_Escape:
            self.sel_type = None; self.sel_tw = None; self.ability_tgt = False
            self.sig_tsel.emit(None); self.update()
        elif k == Qt.Key_Space: self.start_wave()
        elif k == Qt.Key_U and self.sel_tw: self.upgrade(self.sel_tw)
        elif k == Qt.Key_S and self.sel_tw: self.sell(self.sel_tw)
        elif k == Qt.Key_T and self.sel_tw:
            i = T_MODES.index(self.sel_tw.tmode)
            self.sel_tw.tmode = T_MODES[(i + 1) % 4]; self.sig_tsel.emit(self.sel_tw)
        elif k == Qt.Key_L:
            self.ability_tgt = not self.ability_tgt
            if self.ability_tgt: self.sel_type = None; self.sel_tw = None
            self.sig_tsel.emit(None); self.update()
        elif Qt.Key_1 <= k <= Qt.Key_6:
            types = list(TOWERS.keys()); idx = k - Qt.Key_1
            if idx < len(types):
                self.sel_type = types[idx]; self.sel_tw = None; self.ability_tgt = False
                self.sig_tsel.emit(None); self.update()

    # ── Painting ────────────────────────────────────────────
    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.Antialiasing)
        # Terrain
        for r in range(ROWS):
            for c in range(COLS):
                t = self._ter[r][c]
                if t == MapGen.PATH:
                    x, y = c * TILE, r * TILE
                    p.fillRect(x, y, TILE, TILE, QColor(115, 90, 65))
                    p.fillRect(x + 2, y + 2, TILE - 4, TILE - 4, QColor(140, 115, 85))
                    p.setPen(QPen(QColor(90, 70, 50), 1)); p.setBrush(Qt.NoBrush)
                    p.drawRect(x, y, TILE - 1, TILE - 1)
                elif t == MapGen.FOREST:
                    x, y = c * TILE, r * TILE
                    p.fillRect(x, y, TILE, TILE, self._grass[r][c])
                    p.setPen(Qt.NoPen); p.setBrush(QColor(15, 70, 15, 100))
                    for tx, ty in [(8, 30), (20, 25), (32, 32), (14, 12), (28, 10)]:
                        p.drawEllipse(QPointF(x + tx, y + ty), 6, 8)
                elif t == MapGen.ROCK:
                    x, y = c * TILE, r * TILE
                    p.fillRect(x, y, TILE, TILE, QColor(65, 65, 70))
                    p.setPen(Qt.NoPen); p.setBrush(QColor(90, 90, 95))
                    p.drawEllipse(QPointF(x + 14, y + 18), 10, 8)
                    p.drawEllipse(QPointF(x + 28, y + 24), 8, 7)
                    p.setBrush(QColor(110, 110, 115))
                    p.drawEllipse(QPointF(x + 20, y + 14), 7, 6)
                elif t == MapGen.WATER:
                    x, y = c * TILE, r * TILE
                    p.fillRect(x, y, TILE, TILE, QColor(21, 101, 192))
                    p.setPen(QPen(QColor(66, 165, 245, 80), 1))
                    for wy in range(y + 5, y + TILE, 8):
                        p.drawLine(x + 3, wy, x + TILE - 3, wy)
                else:
                    p.fillRect(c * TILE, r * TILE, TILE, TILE, self._grass[r][c])
        # Grid
        p.setPen(QPen(QColor(255, 255, 255, 8), 1))
        for r in range(ROWS + 1): p.drawLine(0, r * TILE, BW, r * TILE)
        for c in range(COLS + 1): p.drawLine(c * TILE, 0, c * TILE, BH)
        # Path arrows
        p.setPen(Qt.NoPen); p.setBrush(QColor(175, 150, 115, 90))
        for i in range(len(self._wps) - 1):
            x1, y1 = self._wps[i]; x2, y2 = self._wps[i + 1]
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2
            if 0 <= mx < COLS and 0 <= my < ROWS:
                px, py = g2p(int(mx), int(my))
                a = math.atan2(y2 - y1, x2 - x1); sz = 5
                pts = [QPointF(px + math.cos(ag) * sz, py + math.sin(ag) * sz)
                       for ag in (a, a + 2.5, a - 2.5)]
                p.drawPolygon(pts)
        # Entry/exit
        p.setBrush(QColor(46, 204, 113, 180))
        p.drawEllipse(QPointF(self._ppx[0][0] + 5, self._ppx[0][1]), 7, 7)
        p.setBrush(QColor(231, 76, 60, 180))
        p.drawEllipse(QPointF(self._ppx[-1][0], self._ppx[-1][1] - 5), 7, 7)
        # Hover
        if self.hover and not self.ended:
            gx, gy = self.hover
            if self.ability_tgt:
                px, py = g2p(gx, gy)
                p.setPen(QPen(QColor(100, 200, 255, 120), 2, Qt.DashLine))
                p.setBrush(QBrush(QColor(100, 200, 255, 25)))
                p.drawEllipse(QPointF(px, py), ABILITY_R, ABILITY_R)
                p.setPen(Qt.NoPen); p.setBrush(QColor(100, 200, 255, 60))
                p.drawEllipse(QPointF(px, py), 8, 8)
            elif self.sel_type:
                ok = self.can_place(gx, gy) and self.gold >= TOWERS[self.sel_type]["cost"]
                p.fillRect(gx * TILE, gy * TILE, TILE, TILE,
                           QColor(0, 255, 0, 50) if ok else QColor(255, 0, 0, 50))
                if ok:
                    px, py = g2p(gx, gy)
                    r = TOWERS[self.sel_type]["rng"]
                    if self._ter[gy][gx] == MapGen.FOREST: r *= 1.15
                    p.setPen(QPen(QColor(255, 255, 255, 50), 1, Qt.DashLine))
                    p.setBrush(QBrush(QColor(255, 255, 255, 15)))
                    p.drawEllipse(QPointF(px, py), r, r)
                    if self._ter[gy][gx] == MapGen.FOREST:
                        p.setPen(QColor(100, 255, 100, 180))
                        p.setFont(QFont("Arial", 8, QFont.Bold))
                        p.drawText(QRectF(gx * TILE, gy * TILE + TILE - 14, TILE, 14),
                                   Qt.AlignCenter, "+15%")
            else:
                ter = self._ter[gy][gx]
                if ter == MapGen.FOREST:
                    p.setPen(QColor(100, 255, 100, 150)); p.setFont(QFont("Arial", 8))
                    p.drawText(QRectF(gx * TILE, gy * TILE, TILE, TILE),
                               Qt.AlignCenter, "🌲\n+RNG")
                elif ter in (MapGen.ROCK, MapGen.WATER):
                    p.setPen(QColor(255, 100, 100, 150)); p.setFont(QFont("Arial", 8))
                    p.drawText(QRectF(gx * TILE, gy * TILE, TILE, TILE),
                               Qt.AlignCenter, "✕")
        # Selected tower
        if self.sel_tw:
            t = self.sel_tw
            p.setPen(QPen(QColor(255, 255, 255, 60), 1, Qt.DashLine))
            p.setBrush(QBrush(QColor(255, 255, 255, 18)))
            p.drawEllipse(QPointF(t.px, t.py), t.rng, t.rng)
            p.setPen(QPen(QColor(255, 255, 0, 200), 2)); p.setBrush(Qt.NoBrush)
            p.drawRect(t.gx * TILE + 1, t.gy * TILE + 1, TILE - 2, TILE - 2)
        # Towers
        for t in self.towers: self._dtower(p, t)
        # Enemies
        for e in self.enemies:
            if e.alive: self._denemy(p, e)
        # Projectiles
        for pr in self.projs:
            if pr.alive: self._dproj(p, pr)
        # Effects
        for f in self.efx:
            if f.alive: self._defx(p, f)
        # Particles
        for pa in self.parts:
            if pa.alive: self._dpart(p, pa)
        # Floating text
        for tx in self.ftxts:
            if tx.alive: self._dftxt(p, tx)
        # Combo
        if self.combo >= 2:
            p.setFont(QFont("Arial", 16, QFont.Bold))
            p.setPen(QColor(255, 80, 255, min(255, 150 + self.combo * 20)))
            p.drawText(QRectF(8, 8, 200, 28), Qt.AlignLeft, f"COMBO x{self.combo}")
        # Ability targeting overlay
        if self.ability_tgt:
            p.setPen(QColor(100, 200, 255, 180)); p.setFont(QFont("Arial", 11, QFont.Bold))
            p.drawText(QRectF(BW // 2 - 80, 8, 160, 24), Qt.AlignCenter,
                       "⚡ Click to Strike!")
        # Game over
        if self.ended:
            p.fillRect(0, 0, BW, BH, QColor(0, 0, 0, 160))
            won = self.wn >= len(WAVES)
            p.setPen(QColor(255, 255, 255)); p.setFont(QFont("Arial", 42, QFont.Bold))
            p.drawText(QRectF(0, BH // 2 - 60, BW, 60), Qt.AlignCenter,
                       "VICTORY!" if won else "GAME OVER")
            st = self.stats
            lines = [f"Kills: {st['kills']}  |  Gold: {st['gold_e']}  |  Best Combo: {self.max_combo}x",
                     f"Towers: {st['tb']} built, {st['ts']} sold  |  Time: {st['time']:.0f}s"]
            p.setFont(QFont("Arial", 12)); p.setPen(QColor(190, 200, 210))
            for i, l in enumerate(lines):
                p.drawText(QRectF(0, BH // 2 + i * 22, BW, 22), Qt.AlignCenter, l)
            p.setFont(QFont("Arial", 14)); p.setPen(QColor(200, 200, 200))
            p.drawText(QRectF(0, BH // 2 + 65, BW, 30), Qt.AlignCenter,
                       "Click 'Restart' or 'New Game'")
        p.end()

    @staticmethod
    def _dtower(p, t):
        br = TILE * 0.4
        p.setPen(Qt.NoPen); p.setBrush(QColor(0, 0, 0, 35))
        p.drawEllipse(QPointF(t.px + 2, t.py + 2), br, br)
        p.setPen(QPen(t.color.darker(150), 2)); p.setBrush(QBrush(t.color.darker(120)))
        p.drawEllipse(QPointF(t.px, t.py), br, br)
        p.setBrush(QBrush(t.color))
        p.drawEllipse(QPointF(t.px, t.py), br * 0.55, br * 0.55)
        tl = br * 0.95
        p.setPen(QPen(t.color.lighter(150), 3, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(t.px, t.py),
                   QPointF(t.px + math.cos(t.angle) * tl, t.py + math.sin(t.angle) * tl))
        if t.level > 1:
            p.setPen(Qt.NoPen); p.setBrush(QColor(255, 215, 0))
            for i in range(t.level - 1):
                p.drawEllipse(QPointF(t.px - 6 + i * 8, t.py - br - 7), 3, 3)
        p.setFont(QFont("Arial", 7, QFont.Bold)); p.setPen(QColor(255, 255, 255, 160))
        p.drawText(QRectF(t.px - 5, t.py + br - 3, 10, 10), Qt.AlignCenter,
                   T_SYMS.get(t.tmode, ""))
        if t.forest:
            p.setPen(Qt.NoPen); p.setBrush(QColor(100, 255, 100, 60))
            p.drawEllipse(QPointF(t.px, t.py), br + 3, br + 3)

    @staticmethod
    def _denemy(p, e):
        p.setPen(Qt.NoPen); p.setBrush(QColor(0, 0, 0, 30))
        p.drawEllipse(QPointF(e.x + 2, e.y + 2), e.radius, e.radius)
        p.setBrush(QBrush(e.color)); p.setPen(QPen(e.color.darker(150), 1))
        p.drawEllipse(QPointF(e.x, e.y), e.radius, e.radius)
        p.setPen(Qt.NoPen); p.setBrush(QColor(255, 255, 255, 45))
        p.drawEllipse(QPointF(e.x - e.radius * 0.3, e.y - e.radius * 0.3),
                      e.radius * 0.35, e.radius * 0.35)
        if e.is_healer:
            p.setPen(QPen(QColor(100, 255, 100, 120 + int(e.heal_flash * 200)), 2))
            p.setBrush(Qt.NoBrush); p.drawEllipse(QPointF(e.x, e.y), e.heal_r, e.heal_r)
        # Status indicators
        has_slow = any(s.tp == "slow" for s in e.fx)
        has_psn = any(s.tp == "poison" for s in e.fx)
        if has_slow:
            p.setPen(Qt.NoPen); p.setBrush(QColor(0, 188, 212, 80))
            p.drawEllipse(QPointF(e.x, e.y), e.radius + 3, e.radius + 3)
        if has_psn:
            p.setPen(Qt.NoPen); p.setBrush(QColor(192, 202, 51, 80))
            p.drawEllipse(QPointF(e.x, e.y), e.radius + 5, e.radius + 5)
        # HP bar
        bw, bh = e.radius * 2.5, 4; bx, by = e.x - bw / 2, e.y - e.radius - 8
        ratio = max(0, e.hp / e.max_hp)
        p.setPen(QPen(QColor(0, 0, 0), 1)); p.setBrush(QColor(50, 0, 0))
        p.drawRect(QRectF(bx, by, bw, bh))
        hc = QColor(50, 205, 50) if ratio > 0.5 else (QColor(255, 165, 0) if ratio > 0.25 else QColor(255, 50, 50))
        p.setBrush(hc); p.setPen(Qt.NoPen)
        p.drawRect(QRectF(bx + 0.5, by + 0.5, max(0, bw * ratio - 1), bh - 1))

    @staticmethod
    def _dproj(p, pr):
        if len(pr.trail) >= 2:
            for i in range(len(pr.trail) - 1):
                a = int(80 * i / len(pr.trail))
                c = QColor(pr.col); c.setAlpha(a)
                p.setPen(QPen(c, 2))
                p.drawLine(QPointF(*pr.trail[i]), QPointF(*pr.trail[i + 1]))
        p.setPen(Qt.NoPen); p.setBrush(QBrush(pr.col))
        sz = 4 if pr.spl > 0 else 3
        p.drawEllipse(QPointF(pr.x, pr.y), sz, sz)

    @staticmethod
    def _defx(p, fx):
        prog = 1.0 - fx.t / fx.dur; r = fx.r * (0.5 + prog * 0.5)
        a = int(fx.col.alpha() * (1.0 - prog))
        c = QColor(fx.col); c.setAlpha(max(0, a))
        p.setPen(QPen(c, 2)); p.setBrush(Qt.NoBrush)
        p.drawEllipse(QPointF(fx.x, fx.y), r, r)

    @staticmethod
    def _dpart(p, pa):
        c = QColor(pa.col); c.setAlpha(int(255 * pa.alpha))
        p.setPen(Qt.NoPen); p.setBrush(c)
        p.drawEllipse(QPointF(pa.x, pa.y), pa.sz * pa.alpha, pa.sz * pa.alpha)

    @staticmethod
    def _dftxt(p, tx):
        c = QColor(tx.col); c.setAlpha(int(255 * tx.alpha))
        p.setPen(c); p.setFont(QFont("Arial", tx.sz, QFont.Bold))
        p.drawText(QPointF(tx.x - 20, tx.y), tx.txt)


# ═══════════════════════════════════════════════════════════════
# Side Panel
# ═══════════════════════════════════════════════════════════════
class SidePanel(QWidget):
    def __init__(self, board: GameBoard):
        super().__init__()
        self.board = board; self.setFixedWidth(230)
        self._build()
        board.sig_tsel.connect(self._on_tsel)
        board.sig_gold.connect(self._on_gold)
        board.sig_lives.connect(self._on_lives)
        board.sig_wave.connect(self._on_wave)
        board.sig_over.connect(self._on_over)
        board.sig_wactive.connect(self._on_wactive)

    def _build(self):
        lo = QVBoxLayout(self); lo.setContentsMargins(8, 8, 8, 8); lo.setSpacing(4)
        self.lb_g = QLabel(); self.lb_g.setStyleSheet("font-size:15px;font-weight:bold;color:#f1c40f;")
        lo.addWidget(self.lb_g)
        self.lb_l = QLabel(); self.lb_l.setStyleSheet("font-size:15px;font-weight:bold;color:#e74c3c;")
        lo.addWidget(self.lb_l)
        self.lb_w = QLabel(); self.lb_w.setStyleSheet("font-size:13px;color:#3498db;")
        lo.addWidget(self.lb_w)
        lo.addWidget(self._sep())
        lo.addWidget(self._title("⚔️ Towers  [1-6]"))
        self.tbtn = {}
        for tt, td in TOWERS.items():
            b = QPushButton(f"{td['name']}  ${td['cost']}\n{td['desc']}")
            b.setCheckable(True); b.setFixedHeight(48)
            b.setStyleSheet(f"""
                QPushButton{{background:{td['color']}22;border:2px solid {td['color']}66;
                    border-radius:4px;color:#ecf0f1;font-size:10px;text-align:left;padding:2px 6px;}}
                QPushButton:hover{{background:{td['color']}44;}}
                QPushButton:checked{{background:{td['color']}77;border-color:{td['color']};}}
            """)
            b.clicked.connect(lambda _, t=tt: self._sel_t(t))
            lo.addWidget(b); self.tbtn[tt] = b
        lo.addWidget(self._sep())
        # Ability
        self.btn_ab = QPushButton("⚡ Lightning [$75]  [L]")
        self.btn_ab.setFixedHeight(32)
        self.btn_ab.setStyleSheet("""
            QPushButton{background:#1565c044;border:2px solid #1565c088;border-radius:4px;
                color:#4dd0e1;font-size:11px;font-weight:bold;}
            QPushButton:hover{background:#1565c066;}
            QPushButton:disabled{color:#555;border-color:#333;}
        """)
        self.btn_ab.clicked.connect(lambda: self._toggle_ability())
        lo.addWidget(self.btn_ab)
        self.lb_ab = QLabel("Ready"); self.lb_ab.setStyleSheet("font-size:9px;color:#4dd0e1;")
        lo.addWidget(self.lb_ab)
        lo.addWidget(self._sep())
        # Tower info
        gb = QGroupBox("Tower Info")
        gb.setStyleSheet("""
            QGroupBox{color:#ecf0f1;border:1px solid #555;border-radius:5px;
                      margin-top:10px;font-size:12px;}
            QGroupBox::title{subcontrol-origin:margin;left:6px;padding:0 3px;}
        """)
        gl = QVBoxLayout(gb)
        self.lb_info = QLabel("Click a tower to inspect"); self.lb_info.setWordWrap(True)
        self.lb_info.setStyleSheet("color:#bdc3c7;font-size:10px;"); gl.addWidget(self.lb_info)
        self.btn_up = QPushButton("⬆️ Upgrade  [U]"); self.btn_up.setVisible(False)
        self.btn_up.setStyleSheet("""
            QPushButton{background:#27ae60;color:white;border:none;border-radius:3px;padding:4px;font-size:11px;}
            QPushButton:hover{background:#2ecc71;} QPushButton:disabled{background:#555;color:#888;}
        """)
        self.btn_up.clicked.connect(lambda: self.board.upgrade(self.board.sel_tw))
        gl.addWidget(self.btn_up)
        self.btn_sell = QPushButton("💰 Sell  [S]"); self.btn_sell.setVisible(False)
        self.btn_sell.setStyleSheet("""
            QPushButton{background:#c0392b;color:white;border:none;border-radius:3px;padding:4px;font-size:11px;}
            QPushButton:hover{background:#e74c3c;}
        """)
        self.btn_sell.clicked.connect(lambda: self.board.sell(self.board.sel_tw))
        gl.addWidget(self.btn_sell)
        lo.addWidget(gb)
        # Wave preview
        lo.addWidget(self._sep())
        lo.addWidget(self._title("📋 Next Wave"))
        self.lb_preview = QLabel("—"); self.lb_preview.setWordWrap(True)
        self.lb_preview.setStyleSheet("color:#bdc3c7;font-size:10px;")
        lo.addWidget(self.lb_preview)
        lo.addStretch()
        # Bottom controls
        self.btn_wave = QPushButton("▶  Send Wave  [Space]")
        self.btn_wave.setStyleSheet("""
            QPushButton{background:#2980b9;color:white;border:none;border-radius:4px;
                padding:7px;font-size:13px;font-weight:bold;}
            QPushButton:hover{background:#3498db;} QPushButton:disabled{background:#555;color:#888;}
        """)
        self.btn_wave.clicked.connect(self.board.start_wave); lo.addWidget(self.btn_wave)
        # Speed + auto
        hl = QHBoxLayout()
        self.btn_spd = QPushButton("⏩1x"); self.btn_spd.setFixedHeight(28)
        self.btn_spd.setStyleSheet("""
            QPushButton{background:#7f8c8d;color:white;border:none;border-radius:3px;font-size:10px;}
            QPushButton:hover{background:#95a5a6;}
        """)
        self.btn_spd.clicked.connect(self._tog_spd); hl.addWidget(self.btn_spd)
        self.cb_auto = QCheckBox("Auto"); self.cb_auto.setStyleSheet("color:#bdc3c7;font-size:10px;")
        self.cb_auto.toggled.connect(lambda v: setattr(self.board, 'auto_w', v))
        hl.addWidget(self.cb_auto); lo.addLayout(hl)
        # Save/Load
        hl2 = QHBoxLayout()
        btn_sv = QPushButton("💾 Save"); btn_sv.setFixedHeight(26)
        btn_sv.setStyleSheet("""
            QPushButton{background:#555;color:#ddd;border:none;border-radius:3px;font-size:10px;}
            QPushButton:hover{background:#777;}
        """)
        btn_sv.clicked.connect(self._save); hl2.addWidget(btn_sv)
        btn_ld = QPushButton("📂 Load"); btn_ld.setFixedHeight(26)
        btn_ld.setStyleSheet(btn_sv.styleSheet())
        btn_ld.clicked.connect(self._load); hl2.addWidget(btn_ld)
        lo.addLayout(hl2)
        self.btn_rst = QPushButton("🔄 Restart"); self.btn_rst.setVisible(False)
        self.btn_rst.setStyleSheet("""
            QPushButton{background:#e67e22;color:white;border:none;border-radius:4px;
                padding:5px;font-size:12px;font-weight:bold;}
            QPushButton:hover{background:#f39c12;}
        """)
        self.btn_rst.clicked.connect(self._restart); lo.addWidget(self.btn_rst)
        self.btn_new = QPushButton("🗺️ New Game"); self.btn_new.setVisible(False)
        self.btn_new.setStyleSheet("""
            QPushButton{background:#8e44ad;color:white;border:none;border-radius:4px;padding:5px;font-size:12px;}
            QPushButton:hover{background:#9b59b6;}
        """)
        self.btn_new.clicked.connect(self._new_game); lo.addWidget(self.btn_new)

    @staticmethod
    def _sep():
        f = QFrame(); f.setFrameShape(QFrame.HLine); f.setStyleSheet("color:#555;"); return f

    @staticmethod
    def _title(t):
        l = QLabel(t); l.setStyleSheet("font-size:12px;font-weight:bold;color:#ecf0f1;"); return l

    def _sel_t(self, tt):
        self.board.sel_tw = None; self.board.sig_tsel.emit(None); self.board.ability_tgt = False
        if self.board.sel_type == tt:
            self.board.sel_type = None; self.tbtn[tt].setChecked(False)
        else:
            for k, b in self.tbtn.items(): b.setChecked(k == tt)
            self.board.sel_type = tt

    def _toggle_ability(self):
        self.board.ability_tgt = not self.board.ability_tgt
        if self.board.ability_tgt:
            self.board.sel_type = None; self.board.sel_tw = None
            self.board.sig_tsel.emit(None)
            for b in self.tbtn.values(): b.setChecked(False)

    def _on_tsel(self, t):
        if t:
            self.board.sel_type = None; self.board.ability_tgt = False
            for b in self.tbtn.values(): b.setChecked(False)
            d = TOWERS[t.type]
            spl = f"{t.spl}" if t.spl > 0 else "None"
            fbn = " ✦Forest" if t.forest else ""
            self.lb_info.setText(
                f"<b style='color:{d['color']}'>{d['name']}</b> Lv.{t.level}{fbn}<br>"
                f"Dmg: {t.dmg:.0f}  Rng: {t.rng:.0f}<br>"
                f"Rate: {t.rate:.1f}/s  Splash: {spl}<br>"
                f"Target: {T_LABELS[t.tmode]}<br>"
                f"Kills: {t.tkills}  Dmg: {t.tdmg:.0f}")
            self.btn_up.setVisible(True); self.btn_sell.setVisible(True)
            if t.level >= 3:
                self.btn_up.setText("⬆️ MAX LEVEL"); self.btn_up.setEnabled(False)
            else:
                c = t.up_cost
                self.btn_up.setText(f"⬆️ Upgrade  ${c}")
                self.btn_up.setEnabled(self.board.gold >= c)
            self.btn_sell.setText(f"💰 Sell  ${t.sell_val}")
        else:
            self.lb_info.setText("Click a tower to inspect")
            self.btn_up.setVisible(False); self.btn_sell.setVisible(False)

    def _on_gold(self, g):
        self.lb_g.setText(f"💰 Gold: {g}")
        t = self.board.sel_tw
        if t and t.level < 3: self.btn_up.setEnabled(g >= t.up_cost)

    def _on_lives(self, l):
        self.lb_l.setText(f"❤️ Lives: {l}")

    def _on_wave(self, c, t):
        self.lb_w.setText(f"🌊 Wave: {c}/{t}")
        self._update_preview()

    def _on_wactive(self, active):
        self.btn_wave.setEnabled(not active and not self.board.ended)
        self.btn_wave.setText("⏳ In progress..." if active else "▶  Send Wave  [Space]")

    def _on_over(self, won):
        self.btn_wave.setEnabled(False); self.btn_rst.setVisible(True); self.btn_new.setVisible(True)
        self.lb_w.setText("🎉 ALL CLEARED!" if won else "💀 DEFEATED")
        if not won: self.btn_wave.setText("💀 Game Over")

    def _update_preview(self):
        wn = self.board.wn
        if wn >= len(WAVES):
            self.lb_preview.setText("All waves complete!"); return
        parts = []
        for et, cn, _ in WAVES[wn]:
            col = ENEMIES[et]["col"]; lbl = ENEMIES[et]["lbl"]
            parts.append(f"<span style='color:{col}'>●</span> {lbl} ×{cn}")
        self.lb_preview.setText("<br>".join(parts))

    def _tog_spd(self):
        if self.board.spd == 1:
            self.board.spd = 2; self.btn_spd.setText("⏩2x")
        else:
            self.board.spd = 1; self.btn_spd.setText("⏩1x")

    def _save(self):
        try:
            with open(SAVE_FILE, 'w') as f: json.dump(self.board.get_save_data(), f)
            self.lb_preview.setText(f"✅ Saved to {SAVE_FILE}")
        except Exception as ex:
            self.lb_preview.setText(f"❌ Save failed: {ex}")

    def _load(self):
        try:
            with open(SAVE_FILE) as f: data = json.load(f)
            self.board.load_save(data); self._refresh_all()
            self.btn_rst.setVisible(False); self.btn_new.setVisible(False)
            self.lb_preview.setText("✅ Game loaded!")
        except FileNotFoundError:
            self.lb_preview.setText("❌ No save file found")
        except Exception as ex:
            self.lb_preview.setText(f"❌ Load failed: {ex}")

    def _restart(self):
        self.btn_rst.setVisible(False); self.btn_new.setVisible(False)
        self.btn_wave.setText("▶  Send Wave  [Space]"); self.btn_wave.setEnabled(True)
        self.board.spd = 1; self.btn_spd.setText("⏩1x"); self.cb_auto.setChecked(False)
        for b in self.tbtn.values(): b.setChecked(False)
        self.board.init_game("Normal", self.board._seed)
        self._refresh_all()

    def _new_game(self):
        self.btn_rst.setVisible(False); self.btn_new.setVisible(False)
        if hasattr(self.window(), '_show_start'):
            self.window()._show_start()

    def _refresh_all(self):
        self._on_gold(self.board.gold); self._on_lives(self.board.lives)
        self._on_wave(self.board.wn + 1, len(WAVES))
        self._on_tsel(None)

    def tick_ui(self):
        cd = self.board.ability_cd
        if cd > 0:
            self.lb_ab.setText(f"Cooldown: {cd:.1f}s")
            self.btn_ab.setEnabled(False)
        else:
            self.lb_ab.setText("Ready" if self.board.gold >= ABILITY_COST else "Need $75")
            self.btn_ab.setEnabled(self.board.gold >= ABILITY_COST and not self.board.ended)
        if self.board.ability_tgt:
            self.btn_ab.setText("⚡ CANCEL [L]")
        else:
            self.btn_ab.setText(f"⚡ Lightning [$75]  [L]")


# ═══════════════════════════════════════════════════════════════
# Main Window
# ═══════════════════════════════════════════════════════════════
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("🏰 Tower Defense — Ultimate Edition")
        self._ui_timer = QTimer(self); self._ui_timer.timeout.connect(self._ui_tick); self._ui_timer.start(100)
        self._show_start()

    def _show_start(self):
        self._ui_timer.stop()
        self._start = StartScreen()
        self._start.sig_start.connect(self._show_game)
        self.setCentralWidget(self._start)
        self.adjustSize(); self.setFixedSize(self.size())

    def _show_game(self, diff, seed):
        self._ui_timer.start(100)
        cw = QWidget(); self.setCentralWidget(cw)
        lo = QHBoxLayout(cw); lo.setContentsMargins(0, 0, 0, 0); lo.setSpacing(0)
        self._board = GameBoard(); self._panel = SidePanel(self._board)
        lo.addWidget(self._board); lo.addWidget(self._panel)
        self._board.init_game(diff, seed)
        self._panel._refresh_all(); self._panel._update_preview()
        self.adjustSize(); self.setFixedSize(self.size())
        self._board.setFocus()

    def _ui_tick(self):
        if hasattr(self, '_panel'): self._panel.tick_ui()


# ═══════════════════════════════════════════════════════════════
# Entry Point
# ═══════════════════════════════════════════════════════════════
def main():
    app = QApplication(sys.argv); app.setStyle("Fusion")
    pal = app.palette()
    pal.setColor(pal.ColorRole.Window, QColor(44, 62, 80))
    pal.setColor(pal.ColorRole.WindowText, QColor(236, 240, 241))
    pal.setColor(pal.ColorRole.Base, QColor(52, 73, 94))
    pal.setColor(pal.ColorRole.Text, QColor(236, 240, 241))
    pal.setColor(pal.ColorRole.Button, QColor(52, 73, 94))
    pal.setColor(pal.ColorRole.ButtonText, QColor(236, 240, 241))
    pal.setColor(pal.ColorRole.Highlight, QColor(52, 152, 219))
    app.setPalette(pal)
    win = MainWindow(); win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()