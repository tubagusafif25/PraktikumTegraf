"""
GUI Largest Monotonically Increasing Subsequence (pygame) - desain minimal.

Jalankan:  python gui.py

Prinsip desain:
  - Visualisasi yang bercerita: warna menggantikan kalimat panjang.
  - Satu bar kontrol ala media player (awal, mundur, play, maju, akhir, progress).
  - Opsi tambahan disembunyikan di menu pengaturan (ikon gear).

Keyboard: SPACE play/pause | <- -> langkah | HOME / END | ESC keluar
Mouse   : klik kotak bilangan = lompat ke langkah | scroll = zoom | drag = geser
"""

import math
import os
import random
import sys
import time
from datetime import datetime

import pygame

from lis import ROOT, build_tree, all_lis, lis_length_fast

W, H = 1200, 760
CONTOH_SLIDE = [4, 1, 13, 7, 0, 2, 8, 11, 3]
MAX_N = 40

C_BG = (22, 24, 30)
C_STAGE = (30, 33, 41)
C_TEXT = (232, 234, 240)
C_MUTED = (130, 136, 152)
C_FAINT = (44, 48, 58)
C_BTN = (48, 52, 64)
C_BTN_HOVER = (66, 72, 88)
C_ACCENT = (64, 140, 230)
C_NODE = (72, 108, 160)
C_EDGE = (78, 86, 106)
C_NEW = (196, 98, 220)
C_CAND = (64, 196, 122)
C_PARENT = (255, 128, 64)
C_GOLD = (255, 196, 40)
C_DARKTXT = (18, 18, 22)

SPEEDS = [0.5, 1, 2, 4, 8]
ANIM = 0.45
STAGE = pygame.Rect(20, 146, W - 40, 470)


def ease(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def parse_numbers(text):
    for sep in ",;\n\t":
        text = text.replace(sep, " ")
    out = []
    for tok in text.split():
        v = float(tok)
        out.append(int(v) if v.is_integer() else v)
    return out


def paste_text():
    try:
        import tkinter
        r = tkinter.Tk()
        r.withdraw()
        s = r.clipboard_get()
        r.destroy()
        return s.replace("\n", " ")
    except Exception:
        return ""


def draw_dashed(surf, color, a, b, width, dash=9):
    length = max(1.0, math.dist(a, b))
    n = max(2, int(length // dash))
    for k in range(0, n, 2):
        t0, t1 = k / n, min(1.0, (k + 1) / n)
        p0 = (a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0)
        p1 = (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)
        pygame.draw.line(surf, color, p0, p1, width)


# ---------------------------------------------------------------- ikon
def icon(surf, name, c, col):
    x, y = c
    if name == "play":
        pygame.draw.polygon(surf, col, [(x - 6, y - 9), (x - 6, y + 9), (x + 9, y)])
    elif name == "pause":
        pygame.draw.rect(surf, col, (x - 7, y - 8, 5, 16))
        pygame.draw.rect(surf, col, (x + 2, y - 8, 5, 16))
    elif name == "next":
        pygame.draw.polygon(surf, col, [(x - 6, y - 7), (x - 6, y + 7), (x + 5, y)])
        pygame.draw.rect(surf, col, (x + 5, y - 7, 3, 14))
    elif name == "prev":
        pygame.draw.polygon(surf, col, [(x + 6, y - 7), (x + 6, y + 7), (x - 5, y)])
        pygame.draw.rect(surf, col, (x - 8, y - 7, 3, 14))
    elif name == "first":
        pygame.draw.rect(surf, col, (x - 9, y - 7, 3, 14))
        pygame.draw.polygon(surf, col, [(x + 1, y - 7), (x + 1, y + 7), (x - 6, y)])
        pygame.draw.polygon(surf, col, [(x + 8, y - 7), (x + 8, y + 7), (x + 1, y)])
    elif name == "last":
        pygame.draw.rect(surf, col, (x + 6, y - 7, 3, 14))
        pygame.draw.polygon(surf, col, [(x - 1, y - 7), (x - 1, y + 7), (x + 6, y)])
        pygame.draw.polygon(surf, col, [(x - 8, y - 7), (x - 8, y + 7), (x - 1, y)])
    elif name == "gear":
        for k in range(8):
            a = k * math.pi / 4
            pygame.draw.line(surf, col, (x + 6 * math.cos(a), y + 6 * math.sin(a)),
                             (x + 10 * math.cos(a), y + 10 * math.sin(a)), 4)
        pygame.draw.circle(surf, col, (x, y), 7, 3)
    elif name == "dice":
        r = pygame.Rect(0, 0, 18, 18)
        r.center = (x, y)
        pygame.draw.rect(surf, col, r, 2, border_radius=4)
        for dx, dy in ((-4, -4), (4, 4), (0, 0)):
            pygame.draw.circle(surf, col, (x + dx, y + dy), 2)


class IconButton:
    def __init__(self, center, name, action, tip, size=40):
        self.rect = pygame.Rect(0, 0, size, size)
        self.rect.center = center
        self.name = name
        self.action = action
        self.tip = tip

    def draw(self, surf, mouse):
        hov = self.rect.collidepoint(mouse)
        if hov:
            pygame.draw.circle(surf, C_BTN_HOVER, self.rect.center, self.rect.w // 2)
        name = self.name() if callable(self.name) else self.name
        icon(surf, name, self.rect.center, C_TEXT)
        return hov


class TextButton:
    def __init__(self, rect, label, action, active=None):
        self.rect = pygame.Rect(rect)
        self.label = label
        self.action = action
        self.active = active

    def draw(self, surf, font, mouse):
        on = self.active() if self.active else False
        col = C_ACCENT if on else (C_BTN_HOVER if self.rect.collidepoint(mouse) else C_BTN)
        pygame.draw.rect(surf, col, self.rect, border_radius=8)
        label = self.label() if callable(self.label) else self.label
        t = font.render(label, True, C_TEXT)
        surf.blit(t, t.get_rect(center=self.rect.center))


class App:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Largest Monotonically Increasing Subsequence")
        self.screen = pygame.display.set_mode((W, H))
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("segoeui,arial", 17)
        self.small = pygame.font.SysFont("segoeui,arial", 13)
        self.status_font = pygame.font.SysFont("segoeui,arial", 22)
        self._fonts = {}

        self.strict = True
        self.decreasing = False
        self.view = "tree"
        self.speed_idx = 1
        self.rand_n = 12
        self.playing = False
        self.last_tick = 0.0
        self.settings_open = False
        self.editing = False
        self.text = ""
        self.error = ""
        self.dragging = False
        self.slider_drag = False
        self.hover_since = (None, 0.0)

        self.build_ui()
        self.load(CONTOH_SLIDE)

    def fnt(self, size, bold=True):
        key = (max(8, int(size)), bold)
        if key not in self._fonts:
            self._fonts[key] = pygame.font.SysFont("segoeui,arial", key[0], bold=bold)
        return self._fonts[key]

    # ------------------------------------------------------------ data
    def load(self, seq):
        self.seq = list(seq)[:MAX_N]
        self.text = " ".join(map(str, self.seq))
        self.error = "" if len(seq) <= MAX_N else f"Dibatasi {MAX_N} bilangan pertama."
        self.recompute()

    def recompute(self):
        s = self.seq
        self.res = build_tree(s, self.strict, self.decreasing)
        self.fast_len = lis_length_fast(s, self.strict, self.decreasing)
        tree_path = self.res.one_lis_indices()
        uniq, seen = [], set()
        for p in [tree_path] + all_lis(s, self.strict, self.decreasing, limit=200):
            key = tuple(s[i] for i in p)
            if p and key not in seen:
                seen.add(key)
                uniq.append(p)
        self.lis_paths = uniq
        self.sel = 0
        self.step = 0
        self.insert_time = 0.0
        self.playing = False
        self.layout()
        self.fit()

    def layout(self):
        res, self.pos, slot = self.res, {}, [0]
        GX, GY = 70, 80

        def place(node, depth):
            kids = res.children.get(node, [])
            if not kids:
                x = slot[0] * GX
                slot[0] += 1
            else:
                xs = [place(c, depth + 1) for c in kids]
                x = (xs[0] + xs[-1]) / 2
            self.pos[node] = (x, depth * GY)
            return x

        place(ROOT, 0)
        xs = [p[0] for p in self.pos.values()]
        ys = [p[1] for p in self.pos.values()]
        self.world = (min(xs) - 40, min(ys) - 40, max(xs) + 40, max(ys) + 40)

    def fit(self):
        x0, y0, x1, y1 = self.world
        ww, wh = max(1, x1 - x0), max(1, y1 - y0)
        self.zoom = min(STAGE.w / ww, (STAGE.h - 40) / wh, 1.6)
        self.pan = (STAGE.centerx - (x0 + ww / 2) * self.zoom,
                    STAGE.y + 20 + (STAGE.h - 40 - wh * self.zoom) / 2 - y0 * self.zoom)

    def to_screen(self, p):
        return (p[0] * self.zoom + self.pan[0], p[1] * self.zoom + self.pan[1])

    # ------------------------------------------------------------ state
    @property
    def n(self):
        return len(self.seq)

    @property
    def done(self):
        return self.step >= self.n

    def cur(self):
        return self.step - 1 if self.step > 0 else None

    def ok(self, a, b):
        if self.decreasing:
            return a > b if self.strict else a >= b
        return a < b if self.strict else a <= b

    def roles(self):
        """Peran setiap indeks pada langkah ini: new / cand / parent / lis."""
        i, roles = self.cur(), {}
        if self.done and self.lis_paths:
            for j in self.lis_paths[self.sel]:
                roles[j] = "lis"
        elif i is not None:
            for j in range(i):
                if self.ok(self.seq[j], self.seq[i]):
                    roles[j] = "cand"
            if self.res.parent[i] != ROOT:
                roles[self.res.parent[i]] = "parent"
            roles[i] = "new"
        return roles

    def status(self):
        if self.n == 0:
            return "Masukkan urutan bilangan", C_MUTED
        if self.step == 0:
            return "Tekan Play untuk membangun tree", C_MUTED
        if self.done:
            return f"Panjang LIS = {self.res.length}", C_GOLD
        i = self.cur()
        p = self.res.parent[i]
        par = "root" if p == ROOT else str(self.seq[p])
        return f"{self.seq[i]}  →  anak dari {par}   ·   level {self.res.level[i]}", C_TEXT

    # ------------------------------------------------------------ ui
    def build_ui(self):
        self.input_rect = pygame.Rect(20, 18, 860, 42)
        self.top_buttons = [
            TextButton((892, 18, 120, 42), "Contoh slide", lambda: self.load(CONTOH_SLIDE)),
        ]
        self.dice = IconButton((1036, 39), "dice", self.random_seq, "Urutan acak", 42)
        self.gear_top = None

        cy = 722
        self.play_buttons = [
            IconButton((60, cy), "first", lambda: self.goto(0), "Awal (Home)"),
            IconButton((104, cy), "prev", lambda: self.step_by(-1), "Mundur (←)"),
            IconButton((152, cy), lambda: "pause" if self.playing else "play",
                       self.toggle_play, "Play / Pause (Spasi)", 48),
            IconButton((200, cy), "next", lambda: self.step_by(1), "Maju (→)"),
            IconButton((244, cy), "last", lambda: self.goto(self.n), "Akhir (End)"),
            IconButton((W - 50, cy), "gear", self.toggle_settings, "Pengaturan"),
        ]
        self.slider = pygame.Rect(290, cy - 3, W - 290 - 160, 6)

        px, py, pw = W - 330, 370, 300
        self.panel = pygame.Rect(px, py, pw, 316)
        x1, x2, bw = px + 110, px + 200, 84
        rows = [py + 16, py + 58, py + 100, py + 142, py + 184]
        self.panel_labels = [("Arah", rows[0]), ("Jenis", rows[1]), ("Tampilan", rows[2]),
                             ("Kecepatan", rows[3]), ("Jumlah acak", rows[4])]
        self.panel_buttons = [
            TextButton((x1, rows[0], bw, 32), "Naik", lambda: self.set_dir(False), lambda: not self.decreasing),
            TextButton((x2, rows[0], bw, 32), "Turun", lambda: self.set_dir(True), lambda: self.decreasing),
            TextButton((x1, rows[1], bw, 32), "<", lambda: self.set_strict(True), lambda: self.strict),
            TextButton((x2, rows[1], bw, 32), "<=", lambda: self.set_strict(False), lambda: not self.strict),
            TextButton((x1, rows[2], bw, 32), "Tree", lambda: self.set_view("tree"), lambda: self.view == "tree"),
            TextButton((x2, rows[2], bw, 32), "Batang", lambda: self.set_view("bar"), lambda: self.view == "bar"),
            TextButton((x1, rows[3], 40, 32), "-", lambda: self.change_speed(-1)),
            TextButton((x2 + 44, rows[3], 40, 32), "+", lambda: self.change_speed(1)),
            TextButton((x1, rows[4], 40, 32), "-", lambda: self.change_rand(-1)),
            TextButton((x2 + 44, rows[4], 40, 32), "+", lambda: self.change_rand(1)),
            TextButton((px + 16, py + 264, pw - 32, 36), "Simpan gambar (PNG)", self.save_png),
        ]

    def set_dir(self, d):
        self.decreasing = d
        self.recompute()

    def set_strict(self, s):
        self.strict = s
        self.recompute()

    def set_view(self, v):
        self.view = v

    def change_speed(self, d):
        self.speed_idx = max(0, min(len(SPEEDS) - 1, self.speed_idx + d))

    def change_rand(self, d):
        self.rand_n = max(3, min(MAX_N, self.rand_n + d))

    def toggle_settings(self):
        self.settings_open = not self.settings_open

    def random_seq(self):
        self.load([random.randint(0, 30) for _ in range(self.rand_n)])

    def apply_text(self):
        try:
            seq = parse_numbers(self.text)
        except ValueError:
            self.error = "Hanya angka, dipisah spasi atau koma."
            return
        if not seq:
            self.error = "Masukkan minimal satu bilangan."
            return
        self.editing = False
        self.load(seq)

    def toggle_play(self):
        if self.done:
            self.goto(0)
        self.playing = not self.playing
        self.last_tick = time.time()

    def goto(self, k):
        self.step = max(0, min(self.n, k))
        self.insert_time = time.time()

    def step_by(self, d):
        self.playing = False
        self.goto(self.step + d)

    def save_png(self):
        os.makedirs("output", exist_ok=True)
        name = datetime.now().strftime("output/lis_%Y%m%d_%H%M%S.png")
        was = self.settings_open
        self.settings_open = False
        self.draw()
        pygame.image.save(self.screen, name)
        self.settings_open = was
        self.error = ""
        self.saved_msg = (f"Tersimpan: {name}", time.time())

    # ------------------------------------------------------------ geometry
    def seq_rects(self):
        if not self.n:
            return []
        gap = 6
        bw = min(58, (W - 40 - gap * (self.n - 1)) / self.n)
        x0 = (W - (self.n * bw + gap * (self.n - 1))) / 2
        return [pygame.Rect(int(x0 + i * (bw + gap)), 80, int(bw), 44) for i in range(self.n)]

    def slider_value(self, x):
        t = (x - self.slider.x) / self.slider.w
        return round(max(0, min(1, t)) * self.n)

    # ------------------------------------------------------------ drawing
    def role_color(self, role, default):
        return {"new": C_NEW, "cand": C_CAND, "parent": C_PARENT, "lis": C_GOLD}.get(role, default)

    def draw_input(self, blink):
        r = self.input_rect
        pygame.draw.rect(self.screen, (16, 18, 23), r, border_radius=8)
        pygame.draw.rect(self.screen, C_ACCENT if self.editing else C_FAINT, r, 2, border_radius=8)
        txt = self.text
        while self.font.size(txt)[0] > r.w - 24 and txt:
            txt = txt[1:]
        col = C_TEXT if (self.text or self.editing) else C_MUTED
        t = self.font.render(txt if (self.text or self.editing) else "Ketik bilangan, mis. 4 1 13 7", True, col)
        self.screen.blit(t, (r.x + 12, r.centery - t.get_height() // 2))
        if self.editing and blink:
            x = r.x + 14 + self.font.size(txt)[0]
            pygame.draw.line(self.screen, C_TEXT, (x, r.y + 10), (x, r.bottom - 10), 2)
        if self.editing:
            h = self.small.render("Enter = terapkan", True, C_MUTED)
            self.screen.blit(h, (r.right - h.get_width() - 12, r.centery - h.get_height() // 2))

    def draw_sequence(self, roles):
        for i, r in enumerate(self.seq_rects()):
            role = roles.get(i)
            if role:
                col = self.role_color(role, C_NODE)
            else:
                col = C_NODE if i < self.step else C_FAINT
            pygame.draw.rect(self.screen, col, r, border_radius=7)
            dark = role in ("cand", "lis")
            t = self.fnt(min(20, r.w * 0.45)).render(str(self.seq[i]), True, C_DARKTXT if dark else C_TEXT)
            self.screen.blit(t, t.get_rect(center=r.center))

    def node_pos(self, i, now):
        target = self.to_screen(self.pos[i])
        if i == self.cur() and not self.done:
            t = ease((now - self.insert_time) / ANIM)
            if t < 1:
                sx, sy = self.seq_rects()[i].center
                return (sx + (target[0] - sx) * t, sy + (target[1] - sy) * t)
        return target

    def draw_tree(self, roles, now):
        self.screen.set_clip(STAGE)
        res = self.res
        r = max(10, 22 * self.zoom)
        P = {ROOT: self.to_screen(self.pos[ROOT])}
        for i in range(self.step):
            P[i] = self.node_pos(i, now)

        lvl_max = max(res.level) if res.level else 0
        for L in range(1, lvl_max + 1):
            y = self.to_screen((0, L * 80))[1]
            t = self.small.render(f"L{L}", True, (72, 78, 94))
            self.screen.blit(t, (STAGE.x + 12, y - t.get_height() // 2))

        sel = self.lis_paths[self.sel] if (self.done and self.lis_paths) else []
        sel_edges = set(zip([ROOT] + sel[:-1], sel))
        for i in range(self.step):
            p = res.parent[i]
            if (p, i) in sel_edges:
                pygame.draw.line(self.screen, C_GOLD, P[p], P[i], 5)
            elif roles.get(i) == "new":
                pygame.draw.line(self.screen, C_PARENT, P[p], P[i], 4)
            else:
                pygame.draw.line(self.screen, C_EDGE, P[p], P[i], 2)
        for a, b in sel_edges:
            if res.parent[b] != a:
                draw_dashed(self.screen, C_GOLD, P[a], P[b], 3)

        pygame.draw.circle(self.screen, C_EDGE, P[ROOT], r * 0.55)
        for i in range(self.step):
            role = roles.get(i)
            col = self.role_color(role, C_NODE)
            pygame.draw.circle(self.screen, col, P[i], r)
            dark = role in ("cand", "lis")
            t = self.fnt(r * 0.8).render(str(self.seq[i]), True, C_DARKTXT if dark else C_TEXT)
            self.screen.blit(t, t.get_rect(center=P[i]))
        self.screen.set_clip(None)

    def draw_bars(self, roles):
        if not self.n:
            return
        lo, hi = min(min(self.seq), 0), max(max(self.seq), 0)
        span = (hi - lo) or 1
        area = pygame.Rect(STAGE.x + 40, STAGE.y + 40, STAGE.w - 80, STAGE.h - 70)
        gap = 8
        bw = (area.w - gap * (self.n - 1)) / self.n
        base = area.bottom - (0 - lo) / span * area.h
        tops = {}
        for i, v in enumerate(self.seq):
            x = area.x + i * (bw + gap)
            y = area.bottom - (v - lo) / span * area.h
            rect = pygame.Rect(int(x), int(min(y, base)), max(2, int(bw)), max(3, int(abs(base - y))))
            role = roles.get(i)
            col = self.role_color(role, C_NODE) if i < self.step else C_FAINT
            pygame.draw.rect(self.screen, col, rect, border_radius=5)
            tops[i] = (rect.centerx, min(y, base))
            t = self.fnt(min(17, bw * 0.45)).render(str(v), True, C_MUTED if i >= self.step else C_TEXT)
            self.screen.blit(t, t.get_rect(midbottom=(rect.centerx, min(y, base) - 4)))
        if self.done and self.lis_paths:
            pts = [tops[i] for i in self.lis_paths[self.sel]]
            if len(pts) > 1:
                pygame.draw.lines(self.screen, C_GOLD, False, pts, 3)

    def draw_legend(self):
        x, y = STAGE.x + 16, STAGE.bottom - 20
        for col, name in ((C_NEW, "baru"), (C_CAND, "kandidat"), (C_PARENT, "parent"), (C_GOLD, "LIS")):
            pygame.draw.circle(self.screen, col, (x + 5, y + 8), 5)
            t = self.small.render(name, True, C_MUTED)
            self.screen.blit(t, (x + 14, y))
            x += t.get_width() + 32

    def draw_status_and_chips(self):
        text, col = self.status()
        t = self.status_font.render(text, True, col)
        self.screen.blit(t, t.get_rect(center=(W // 2, 640)))

        self.chips = []
        if not (self.done and self.lis_paths):
            return
        items = []
        for k, p in enumerate(self.lis_paths):
            items.append((k, " → ".join(str(self.seq[i]) for i in p)))
        widths = [self.font.size(s)[0] + 24 for _, s in items]
        total, shown = 0, 0
        for w_ in widths:
            if total + w_ + 8 > W - 140:
                break
            total += w_ + 8
            shown += 1
        x = (W - total) // 2
        for (k, s), w_ in zip(items[:shown], widths[:shown]):
            rect = pygame.Rect(x, 664, w_, 30)
            active = k == self.sel
            pygame.draw.rect(self.screen, C_GOLD if active else C_BTN, rect, border_radius=15)
            tt = self.font.render(s, True, C_DARKTXT if active else C_TEXT)
            self.screen.blit(tt, tt.get_rect(center=rect.center))
            self.chips.append((rect, k))
            x += w_ + 8
        if shown < len(items):
            m = self.small.render(f"+{len(items) - shown}", True, C_MUTED)
            self.screen.blit(m, (x, 671))

    def draw_playbar(self, mouse):
        hovered = None
        for b in self.play_buttons:
            if b.draw(self.screen, mouse):
                hovered = b
        s = self.slider
        pygame.draw.rect(self.screen, C_FAINT, s, border_radius=3)
        frac = self.step / self.n if self.n else 0
        pygame.draw.rect(self.screen, C_ACCENT, (s.x, s.y, int(s.w * frac), s.h), border_radius=3)
        pygame.draw.circle(self.screen, C_TEXT, (s.x + int(s.w * frac), s.centery), 8)
        t = self.small.render(f"{self.step} / {self.n}", True, C_MUTED)
        self.screen.blit(t, (s.right + 16, s.centery - t.get_height() // 2))
        return hovered

    def draw_settings(self, mouse):
        p = self.panel
        pygame.draw.rect(self.screen, (40, 44, 55), p, border_radius=12)
        pygame.draw.rect(self.screen, C_FAINT, p, 1, border_radius=12)
        for name, y in self.panel_labels:
            t = self.font.render(name, True, C_MUTED)
            self.screen.blit(t, (p.x + 16, y + 16 - t.get_height() // 2))
        for b in self.panel_buttons:
            b.draw(self.screen, self.font, mouse)
        vals = [(f"{SPEEDS[self.speed_idx]}x", self.panel_labels[3][1]), (str(self.rand_n), self.panel_labels[4][1])]
        for v, y in vals:
            t = self.font.render(v, True, C_TEXT)
            self.screen.blit(t, t.get_rect(center=(p.x + 110 + 40 + (174 - 40 - 44) // 2 + 4, y + 16)))
        ok = "cocok" if self.fast_len == self.res.length else "TIDAK cocok"
        t = self.small.render(f"Verifikasi O(n log n): {self.fast_len} ({ok})", True, C_MUTED)
        self.screen.blit(t, (p.x + 16, p.y + 234))

    def draw(self):
        now = time.time()
        mouse = pygame.mouse.get_pos()
        self.screen.fill(C_BG)

        self.draw_input(int(now * 2) % 2 == 0)
        for b in self.top_buttons:
            b.draw(self.screen, self.font, mouse)
        dice_hover = self.dice.draw(self.screen, mouse)

        roles = self.roles()
        self.draw_sequence(roles)
        pygame.draw.rect(self.screen, C_STAGE, STAGE, border_radius=12)
        if self.view == "tree":
            self.draw_tree(roles, now)
        else:
            self.draw_bars(roles)
        self.draw_legend()

        if self.error:
            t = self.small.render(self.error, True, (240, 100, 100))
            self.screen.blit(t, (STAGE.right - t.get_width() - 14, STAGE.bottom - 22))
        elif getattr(self, "saved_msg", None) and now - self.saved_msg[1] < 3:
            t = self.small.render(self.saved_msg[0], True, C_CAND)
            self.screen.blit(t, (STAGE.right - t.get_width() - 14, STAGE.bottom - 22))

        self.draw_status_and_chips()
        hovered = self.draw_playbar(mouse)
        if dice_hover:
            hovered = self.dice
        if self.settings_open:
            self.draw_settings(mouse)
        self.draw_tooltip(hovered, now)

    def draw_tooltip(self, btn, now):
        if btn is not self.hover_since[0]:
            self.hover_since = (btn, now)
            return
        if btn is None or now - self.hover_since[1] < 0.5:
            return
        t = self.small.render(btn.tip, True, C_TEXT)
        r = t.get_rect()
        r.inflate_ip(14, 8)
        r.midbottom = (btn.rect.centerx, btn.rect.y - 6)
        r.clamp_ip(self.screen.get_rect())
        pygame.draw.rect(self.screen, (60, 64, 78), r, border_radius=6)
        self.screen.blit(t, t.get_rect(center=r.center))

    # ------------------------------------------------------------ events
    def click(self, pos):
        if self.settings_open:
            for b in self.panel_buttons:
                if b.rect.collidepoint(pos):
                    b.action()
                    return
            if not self.panel.collidepoint(pos) and not self.play_buttons[-1].rect.collidepoint(pos):
                self.settings_open = False
                return
            if self.panel.collidepoint(pos):
                return
        if self.input_rect.collidepoint(pos):
            self.editing = True
            return
        if self.editing:
            self.editing = False
        for b in self.top_buttons + [self.dice] + self.play_buttons:
            if b.rect.collidepoint(pos):
                b.action()
                return
        for rect, k in getattr(self, "chips", []):
            if rect.collidepoint(pos):
                self.sel = k
                return
        if self.slider.inflate(0, 20).collidepoint(pos):
            self.slider_drag = True
            self.playing = False
            self.goto(self.slider_value(pos[0]))
            return
        for i, r in enumerate(self.seq_rects()):
            if r.collidepoint(pos):
                self.playing = False
                self.goto(i + 1)
                return
        if STAGE.collidepoint(pos) and self.view == "tree":
            self.dragging = True
            self.drag_last = pos

    def key(self, e):
        if self.editing:
            if e.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.apply_text()
            elif e.key == pygame.K_ESCAPE:
                self.editing = False
                self.text = " ".join(map(str, self.seq))
                self.error = ""
            elif e.key == pygame.K_BACKSPACE:
                self.text = self.text[:-1]
            elif e.key == pygame.K_v and e.mod & pygame.KMOD_CTRL:
                self.text += paste_text()
            elif e.key == pygame.K_a and e.mod & pygame.KMOD_CTRL:
                self.text = ""
            elif e.unicode and (e.unicode.isdigit() or e.unicode in " ,;.-"):
                self.text += e.unicode
            return
        acts = {pygame.K_SPACE: self.toggle_play, pygame.K_RIGHT: lambda: self.step_by(1),
                pygame.K_LEFT: lambda: self.step_by(-1), pygame.K_HOME: lambda: self.goto(0),
                pygame.K_END: lambda: self.goto(self.n)}
        if e.key in acts:
            acts[e.key]()

    def zoom_at(self, pos, f):
        nz = max(0.2, min(3.0, self.zoom * f))
        k = nz / self.zoom
        self.pan = (pos[0] - (pos[0] - self.pan[0]) * k, pos[1] - (pos[1] - self.pan[1]) * k)
        self.zoom = nz

    def update(self):
        if self.playing and time.time() - self.last_tick >= 1.0 / SPEEDS[self.speed_idx]:
            self.last_tick = time.time()
            self.goto(self.step + 1)
            if self.done:
                self.playing = False

    def run(self):
        while True:
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    pygame.quit()
                    return
                if e.type == pygame.KEYDOWN:
                    if e.key == pygame.K_ESCAPE and not self.editing:
                        if self.settings_open:
                            self.settings_open = False
                        else:
                            pygame.quit()
                            return
                    else:
                        self.key(e)
                elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                    self.click(e.pos)
                elif e.type == pygame.MOUSEBUTTONUP and e.button == 1:
                    self.dragging = self.slider_drag = False
                elif e.type == pygame.MOUSEMOTION:
                    if self.slider_drag:
                        self.goto(self.slider_value(e.pos[0]))
                    elif self.dragging:
                        dx, dy = e.pos[0] - self.drag_last[0], e.pos[1] - self.drag_last[1]
                        self.pan = (self.pan[0] + dx, self.pan[1] + dy)
                        self.drag_last = e.pos
                elif e.type == pygame.MOUSEWHEEL and STAGE.collidepoint(pygame.mouse.get_pos()):
                    self.zoom_at(pygame.mouse.get_pos(), 1.1 if e.y > 0 else 1 / 1.1)
            self.update()
            self.draw()
            pygame.display.flip()
            self.clock.tick(60)


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    App().run()
    sys.exit(0)
