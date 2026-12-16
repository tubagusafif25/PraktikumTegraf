"""
GUI interaktif The Knight's Tour (pygame).

Jalankan:  python gui.py

Kontrol mouse : klik kotak di papan = pilih posisi awal kuda
                (di Mode Manual: klik kotak tujuan untuk menggerakkan kuda)
Keyboard      : SPACE play/pause | -> / <- langkah maju/mundur | R reset
                O open | C closed | + / - kecepatan | N nomor | L garis
                M mode manual | H petunjuk | S simpan gambar | ESC keluar
"""

import os
import sys
import time
from datetime import datetime

import pygame

from knight_tour import (solve, validate, neighbors, is_attacking, to_notation,
                         tour_exists, why_impossible)

# ---------------------------------------------------------------- tampilan
W, H = 1120, 760
BOARD_PX = 700
PANEL_X = BOARD_PX + 40
MARGIN = 30

C_BG = (24, 26, 33)
C_PANEL = (34, 37, 46)
C_LIGHT = (238, 217, 181)
C_DARK = (181, 136, 99)
C_LINE = (25, 90, 200)
C_CLOSE = (210, 40, 60)
C_START = (40, 170, 90)
C_CUR = (255, 200, 40)
C_TEXT = (230, 232, 238)
C_MUTED = (150, 155, 170)
C_BTN = (58, 63, 78)
C_BTN_HOVER = (78, 85, 105)
C_BTN_ON = (45, 120, 200)
C_HINT = (60, 200, 120)
C_ERR = (240, 90, 90)
C_OK = (90, 210, 130)

SPEEDS = [1, 2, 4, 8, 15, 30, 60]


class Button:
    def __init__(self, rect, label, action, toggle=None, key_hint=""):
        self.rect = pygame.Rect(rect)
        self.label = label
        self.action = action
        self.toggle = toggle  # fungsi -> bool (aktif / tidak)
        self.key_hint = key_hint

    def draw(self, surf, font, small, mouse):
        on = self.toggle() if self.toggle else False
        color = C_BTN_ON if on else (C_BTN_HOVER if self.rect.collidepoint(mouse) else C_BTN)
        pygame.draw.rect(surf, color, self.rect, border_radius=7)
        label = self.label() if callable(self.label) else self.label
        t = font.render(label, True, C_TEXT)
        surf.blit(t, t.get_rect(center=self.rect.center))
        if self.key_hint:
            k = small.render(self.key_hint, True, C_MUTED)
            surf.blit(k, (self.rect.right - k.get_width() - 5, self.rect.bottom - k.get_height() - 1))


class App:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Teori Graf - The Knight's Tour")
        self.screen = pygame.display.set_mode((W, H))
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("segoeui,arial", 17)
        self.small = pygame.font.SysFont("segoeui,arial", 12)
        self.big = pygame.font.SysFont("segoeui,arial", 24, bold=True)
        self.mono = pygame.font.SysFont("consolas,couriernew", 14)
        self.knight_font = None
        for name in ("segoeuisymbol", "dejavusans", "arialunicodems"):
            path = pygame.font.match_font(name)
            if path:
                self.knight_font = path
                break

        # state
        self.n = 8
        self.closed = False
        self.start = (0, 0)
        self.path = None        # hasil solver
        self.step = 0           # jumlah kotak yang sudah ditampilkan
        self.playing = False
        self.speed_idx = 3
        self.last_tick = 0.0
        self.show_numbers = True
        self.show_lines = True
        self.show_hints = True
        self.manual = False
        self.manual_path = []
        self.info = {}
        self.message = ("Klik kotak untuk memilih posisi awal, lalu tekan 'Cari Tour'.", C_MUTED)
        self.build_buttons()
        self.reset()

    # ------------------------------------------------------------ geometry
    @property
    def cell(self):
        return (BOARD_PX - 2 * MARGIN) // self.n

    @property
    def origin(self):
        size = self.cell * self.n
        return MARGIN + (BOARD_PX - 2 * MARGIN - size) // 2, MARGIN + (H - 2 * MARGIN - size) // 2

    def sq_rect(self, sq):
        r, c = sq
        ox, oy = self.origin
        return pygame.Rect(ox + c * self.cell, oy + (self.n - 1 - r) * self.cell, self.cell, self.cell)

    def sq_center(self, sq):
        return self.sq_rect(sq).center

    def sq_at(self, pos):
        ox, oy = self.origin
        x, y = pos[0] - ox, pos[1] - oy
        if x < 0 or y < 0:
            return None
        c, rr = x // self.cell, y // self.cell
        if c >= self.n or rr >= self.n:
            return None
        return (self.n - 1 - rr, c)

    # ------------------------------------------------------------ actions
    def build_buttons(self):
        x, w, h, g = PANEL_X, 168, 34, 8
        x2 = x + w + g
        y = 90
        B = []
        B.append(Button((x, y, 80, h), "- Papan", lambda: self.change_size(-1)))
        B.append(Button((x + 88, y, 80, h), "+ Papan", lambda: self.change_size(1)))
        B.append(Button((x2, y, w, h), "Kotak awal acak", self.random_start))
        y += h + g
        B.append(Button((x, y, w, h), "Open tour", lambda: self.set_mode(False),
                        toggle=lambda: not self.closed, key_hint="O"))
        B.append(Button((x2, y, w, h), "Closed tour", lambda: self.set_mode(True),
                        toggle=lambda: self.closed, key_hint="C"))
        y += h + g
        B.append(Button((x, y, w * 2 + g, h + 6), "Cari Tour (Warnsdorff)", self.run_solver))
        y += h + 6 + g
        B.append(Button((x, y, w, h), lambda: "Pause" if self.playing else "Play",
                        self.toggle_play, key_hint="SPACE"))
        B.append(Button((x2, y, w, h), "Tampil semua", self.show_all))
        y += h + g
        B.append(Button((x, y, w, h), "< Mundur", lambda: self.step_by(-1), key_hint="<-"))
        B.append(Button((x2, y, w, h), "Maju >", lambda: self.step_by(1), key_hint="->"))
        y += h + g
        B.append(Button((x, y, 80, h), "Lambat", lambda: self.change_speed(-1), key_hint="-"))
        B.append(Button((x + 88, y, 80, h), "Cepat", lambda: self.change_speed(1), key_hint="+"))
        B.append(Button((x2, y, w, h), "Reset", self.reset, key_hint="R"))
        y += h + g
        B.append(Button((x, y, w, h), "Nomor langkah", self.tog("show_numbers"),
                        toggle=lambda: self.show_numbers, key_hint="N"))
        B.append(Button((x2, y, w, h), "Garis rute", self.tog("show_lines"),
                        toggle=lambda: self.show_lines, key_hint="L"))
        y += h + g
        B.append(Button((x, y, w, h), "Mode manual", self.toggle_manual,
                        toggle=lambda: self.manual, key_hint="M"))
        B.append(Button((x2, y, w, h), "Petunjuk derajat", self.tog("show_hints"),
                        toggle=lambda: self.show_hints, key_hint="H"))
        y += h + g
        B.append(Button((x, y, w, h), "Simpan gambar", self.save_png, key_hint="S"))
        B.append(Button((x2, y, w, h), "Ekspor rute .txt", self.export_txt))
        self.buttons = B
        self.info_y = y + h + 16

    def tog(self, attr):
        def f():
            setattr(self, attr, not getattr(self, attr))
        return f

    def set_msg(self, text, color=C_MUTED):
        self.message = (text, color)

    def reset(self):
        self.path = None
        self.step = 0
        self.playing = False
        self.manual_path = [self.start] if self.manual else []
        self.info = {}
        if not self.manual:
            self.set_msg("Klik kotak untuk memilih posisi awal, lalu tekan 'Cari Tour'.")

    def change_size(self, d):
        n = max(5, min(12, self.n + d))
        if n != self.n:
            self.n = n
            self.start = (min(self.start[0], n - 1), min(self.start[1], n - 1))
            self.reset()
            self.set_msg(f"Ukuran papan: {n}x{n}")

    def random_start(self):
        import random
        self.start = (random.randrange(self.n), random.randrange(self.n))
        self.reset()
        self.set_msg(f"Kotak awal acak: {to_notation(*self.start)}")

    def set_mode(self, closed):
        self.closed = closed
        self.reset()
        self.set_msg("Mode: " + ("closed tour (Hamilton cycle)" if closed else "open tour (Hamilton path)"))

    def run_solver(self):
        if self.manual:
            self.manual = False
        if not tour_exists(self.n, self.closed, self.start):
            self.reset()
            self.set_msg(why_impossible(self.n, self.closed, self.start), C_ERR)
            return
        self.set_msg("Mencari tour...", C_CUR)
        self.draw()
        pygame.display.flip()
        res = solve(self.n, self.start, self.closed)
        if not res.found:
            self.reset()
            self.set_msg("Tour tidak ditemukan dalam batas waktu.", C_ERR)
            return
        ok, msg = validate(res.path, self.n, self.closed)
        self.path = res.path
        self.step = 1
        self.playing = True
        self.last_tick = time.time()
        self.info = {
            "Metode": res.method,
            "Percobaan/node": str(res.attempts),
            "Waktu": f"{res.elapsed * 1000:.1f} ms",
            "Validasi": msg,
        }
        self.set_msg(f"Tour ditemukan! {'Semua langkah sah.' if ok else msg}", C_OK if ok else C_ERR)

    def toggle_play(self):
        if self.path:
            if self.step >= len(self.path):
                self.step = 1
            self.playing = not self.playing
            self.last_tick = time.time()

    def show_all(self):
        if self.path:
            self.step = len(self.path)
            self.playing = False

    def step_by(self, d):
        if self.manual:
            if d < 0 and len(self.manual_path) > 1:
                self.manual_path.pop()
            return
        if self.path:
            self.playing = False
            self.step = max(1, min(len(self.path), self.step + d))

    def change_speed(self, d):
        self.speed_idx = max(0, min(len(SPEEDS) - 1, self.speed_idx + d))

    def toggle_manual(self):
        self.manual = not self.manual
        self.reset()
        if self.manual:
            self.set_msg("Mode manual: klik kotak hijau untuk melangkah. '<-' = undo.", C_HINT)

    # ------------------------------------------------------------ manual
    def manual_move(self, sq):
        cur = self.manual_path[-1]
        if sq in self.manual_path or not is_attacking(cur, sq):
            self.set_msg("Langkah tidak sah! Kuda bergerak bentuk L ke kotak yang belum dikunjungi.", C_ERR)
            return
        self.manual_path.append(sq)
        total = self.n * self.n
        if len(self.manual_path) == total:
            closed = is_attacking(sq, self.manual_path[0])
            self.set_msg("Selamat! Tour lengkap" + (" dan tertutup (closed)!" if closed else " (open)."), C_OK)
        elif not self.free_moves(sq, self.manual_path):
            self.set_msg(f"Buntu di langkah {len(self.manual_path)}/{total}. Tekan '<-' untuk undo.", C_ERR)
        else:
            self.set_msg(f"Langkah {len(self.manual_path)}/{total}", C_HINT)

    def free_moves(self, sq, visited):
        vs = set(visited)
        return [nb for nb in neighbors(*sq, self.n) if nb not in vs]

    # ------------------------------------------------------------ files
    def save_png(self):
        os.makedirs("output", exist_ok=True)
        name = datetime.now().strftime("output/tour_%Y%m%d_%H%M%S.png")
        rect = pygame.Rect(0, 0, BOARD_PX, H)
        pygame.image.save(self.screen.subsurface(rect), name)
        self.set_msg(f"Gambar disimpan: {name}", C_OK)

    def export_txt(self):
        path = self.current_path()
        if not path:
            self.set_msg("Belum ada rute untuk diekspor.", C_ERR)
            return
        os.makedirs("output", exist_ok=True)
        name = datetime.now().strftime("output/rute_%Y%m%d_%H%M%S.txt")
        with open(name, "w", encoding="utf-8") as f:
            f.write(f"Knight's Tour {self.n}x{self.n} - "
                    f"{'closed' if self.closed else 'open'} - start {to_notation(*path[0])}\n")
            for i, sq in enumerate(path, 1):
                f.write(f"{i:>3}. {to_notation(*sq)}\n")
        self.set_msg(f"Rute diekspor: {name}", C_OK)

    def current_path(self):
        if self.manual:
            return self.manual_path
        return self.path[:self.step] if self.path else []

    # ------------------------------------------------------------ drawing
    def draw_knight(self, sq):
        rect = self.sq_rect(sq)
        pygame.draw.circle(self.screen, C_CUR, rect.center, int(self.cell * 0.42), 4)
        if self.knight_font:
            f = pygame.font.Font(self.knight_font, int(self.cell * 0.75))
            t = f.render("♞", True, (20, 20, 20))
        else:
            t = self.big.render("N", True, (20, 20, 20))
        self.screen.blit(t, t.get_rect(center=rect.center))

    def draw_board(self):
        n, cs = self.n, self.cell
        path = self.current_path()
        order = {sq: i + 1 for i, sq in enumerate(path)}

        for r in range(n):
            for c in range(n):
                rect = self.sq_rect((r, c))
                pygame.draw.rect(self.screen, C_LIGHT if (r + c) % 2 else C_DARK, rect)
        # label koordinat
        ox, oy = self.origin
        for i in range(n):
            t = self.small.render(chr(97 + i), True, C_MUTED)
            self.screen.blit(t, (ox + i * cs + cs // 2 - t.get_width() // 2, oy + n * cs + 4))
            t = self.small.render(str(n - i), True, C_MUTED)
            self.screen.blit(t, (ox - t.get_width() - 6, oy + i * cs + cs // 2 - t.get_height() // 2))

        # kotak awal
        pygame.draw.rect(self.screen, C_START, self.sq_rect(self.start), 4)

        # garis rute
        if self.show_lines and len(path) > 1:
            pts = [self.sq_center(sq) for sq in path]
            pygame.draw.lines(self.screen, C_LINE, False, pts, 3)
            full = len(path) == n * n
            if full and is_attacking(path[-1], path[0]) and (self.closed or self.manual):
                pygame.draw.line(self.screen, C_CLOSE, pts[-1], pts[0], 4)
            for p in pts:
                pygame.draw.circle(self.screen, C_LINE, p, 4)

        # nomor langkah
        if self.show_numbers:
            nf = pygame.font.SysFont("segoeui,arial", max(11, cs // 3), bold=True)
            for sq, k in order.items():
                if path and sq == path[-1]:
                    continue
                rect = self.sq_rect(sq)
                t = nf.render(str(k), True, (15, 15, 15))
                bg = t.get_rect(center=(rect.centerx, rect.centery))
                bg.inflate_ip(6, 2)
                pygame.draw.rect(self.screen, (255, 255, 255), bg, border_radius=4)
                self.screen.blit(t, t.get_rect(center=bg.center))

        # petunjuk derajat (Warnsdorff) untuk langkah berikutnya
        if path and self.show_hints and (self.manual or (self.path and self.step < len(self.path))):
            cur = path[-1]
            visited = set(path)
            hf = pygame.font.SysFont("segoeui,arial", max(11, cs // 4), bold=True)
            for nb in neighbors(*cur, n):
                if nb in visited:
                    continue
                deg = sum(1 for x in neighbors(*nb, n) if x not in visited and x != nb)
                rect = self.sq_rect(nb).inflate(-cs // 4, -cs // 4)
                pygame.draw.rect(self.screen, C_HINT, rect, 3, border_radius=6)
                t = hf.render(str(deg), True, (10, 90, 40))
                self.screen.blit(t, (rect.right - t.get_width() - 3, rect.top + 1))

        if path:
            self.draw_knight(path[-1])

    def draw_panel(self, mouse):
        pygame.draw.rect(self.screen, C_PANEL, (BOARD_PX + 20, 0, W - BOARD_PX - 20, H))
        t = self.big.render("The Knight's Tour", True, C_TEXT)
        self.screen.blit(t, (PANEL_X, 18))
        sub = (f"Papan {self.n}x{self.n} | Start {to_notation(*self.start)} | "
               f"{'Closed' if self.closed else 'Open'} | {SPEEDS[self.speed_idx]} langkah/dtk")
        self.screen.blit(self.font.render(sub, True, C_MUTED), (PANEL_X, 55))

        for b in self.buttons:
            b.draw(self.screen, self.font, self.small, mouse)

        y = self.info_y
        path = self.current_path()
        total = self.n * self.n
        lines = [f"Langkah  : {len(path)}/{total}"]
        if path:
            lines.append(f"Posisi   : {to_notation(*path[-1])}")
        for k, v in self.info.items():
            lines.append(f"{k:<9}: {v}")
        for ln in lines:
            self.screen.blit(self.mono.render(ln, True, C_TEXT), (PANEL_X, y))
            y += 19

        # rute terakhir
        if path:
            y += 4
            tail = path[-8:]
            txt = " > ".join(to_notation(*s) for s in tail)
            if len(path) > 8:
                txt = "... > " + txt
            self.screen.blit(self.small.render("Rute: " + txt, True, C_MUTED), (PANEL_X, y))
            y += 18

        # pesan status (dibungkus)
        msg, col = self.message
        words, line = msg.split(), ""
        y = H - 70
        for w_ in words:
            test = (line + " " + w_).strip()
            if self.font.size(test)[0] > W - PANEL_X - 20:
                self.screen.blit(self.font.render(line, True, col), (PANEL_X, y))
                y += 21
                line = w_
            else:
                line = test
        self.screen.blit(self.font.render(line, True, col), (PANEL_X, y))

    def draw(self):
        mouse = pygame.mouse.get_pos()
        self.screen.fill(C_BG)
        self.draw_board()
        self.draw_panel(mouse)

    # ------------------------------------------------------------ loop
    def handle_click(self, pos):
        for b in self.buttons:
            if b.rect.collidepoint(pos):
                b.action()
                return
        sq = self.sq_at(pos)
        if sq is None:
            return
        if self.manual:
            self.manual_move(sq)
        else:
            self.start = sq
            self.reset()
            self.set_msg(f"Posisi awal: {to_notation(*sq)}. Tekan 'Cari Tour'.")

    def handle_key(self, key):
        k = pygame
        actions = {
            k.K_SPACE: self.toggle_play, k.K_RIGHT: lambda: self.step_by(1),
            k.K_LEFT: lambda: self.step_by(-1), k.K_r: self.reset,
            k.K_o: lambda: self.set_mode(False), k.K_c: lambda: self.set_mode(True),
            k.K_EQUALS: lambda: self.change_speed(1), k.K_PLUS: lambda: self.change_speed(1),
            k.K_KP_PLUS: lambda: self.change_speed(1), k.K_MINUS: lambda: self.change_speed(-1),
            k.K_KP_MINUS: lambda: self.change_speed(-1), k.K_n: self.tog("show_numbers"),
            k.K_l: self.tog("show_lines"), k.K_h: self.tog("show_hints"),
            k.K_m: self.toggle_manual, k.K_s: self.save_png, k.K_RETURN: self.run_solver,
        }
        if key in actions:
            actions[key]()

    def update(self):
        if self.playing and self.path:
            interval = 1.0 / SPEEDS[self.speed_idx]
            now = time.time()
            while now - self.last_tick >= interval and self.step < len(self.path):
                self.step += 1
                self.last_tick += interval
            if self.step >= len(self.path):
                self.playing = False
                tail = " Kotak terakhir menyerang kotak awal (closed)." if self.closed else ""
                self.set_msg(f"Tour selesai: {len(self.path)} kotak dikunjungi.{tail}", C_OK)

    def run(self):
        while True:
            for e in pygame.event.get():
                if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
                    pygame.quit()
                    return
                if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                    self.handle_click(e.pos)
                elif e.type == pygame.KEYDOWN:
                    self.handle_key(e.key)
            self.update()
            self.draw()
            pygame.display.flip()
            self.clock.tick(60)


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    App().run()
    sys.exit(0)
