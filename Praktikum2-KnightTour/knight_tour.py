"""
Inti algoritma The Knight's Tour (Teori Graf - Pertemuan Traversal).

Pemodelan graph:
  - Setiap kotak papan N x N adalah sebuah VERTEX.
  - Dua kotak dihubungkan EDGE jika kuda bisa melompat dari satu ke yang lain.
  - Knight's tour = HAMILTON PATH pada graph ini (open tour).
  - Closed tour   = HAMILTON CYCLE (kotak terakhir menyerang kotak awal).

Algoritma:
  1. Warnsdorff's heuristic: dari posisi sekarang, selalu pilih kotak
     berikutnya yang memiliki DERAJAT (jumlah langkah lanjutan yang belum
     dikunjungi) paling kecil. Kotak yang "sulit dijangkau" dihabiskan dulu.
     Jika ada seri, dipilih secara acak (seed) agar bisa dicoba ulang.
  2. Untuk closed tour, Warnsdorff dicoba berkali-kali sampai kotak terakhir
     bertetangga dengan kotak awal.
  3. Jika heuristik gagal, dipakai BACKTRACKING (DFS) dengan urutan
     Warnsdorff dan batas waktu, sehingga algoritma tetap lengkap.
"""

import random
import time

MOVES = [(2, 1), (1, 2), (-1, 2), (-2, 1), (-2, -1), (-1, -2), (1, -2), (2, -1)]


def neighbors(r, c, n):
    """Vertex-vertex yang bertetangga dengan (r, c) pada graph kuda."""
    for dr, dc in MOVES:
        nr, nc = r + dr, c + dc
        if 0 <= nr < n and 0 <= nc < n:
            yield nr, nc


def to_notation(r, c):
    """(baris, kolom) -> notasi catur, baris 0 = rank 1. Mis. (0,0) -> 'a1'."""
    return f"{chr(ord('a') + c)}{r + 1}"


def from_notation(s, n):
    s = s.strip().lower()
    if len(s) < 2 or not s[0].isalpha() or not s[1:].isdigit():
        raise ValueError(f"Notasi '{s}' tidak valid (contoh: a1)")
    c, r = ord(s[0]) - ord("a"), int(s[1:]) - 1
    if not (0 <= r < n and 0 <= c < n):
        raise ValueError(f"Kotak '{s}' di luar papan {n}x{n}")
    return r, c


def is_attacking(a, b):
    """Apakah kotak a dan b saling diserang kuda (bertetangga di graph)?"""
    dr, dc = abs(a[0] - b[0]), abs(a[1] - b[1])
    return (dr, dc) in ((1, 2), (2, 1))


def tour_exists(n, closed, start=None):
    """
    Syarat keberadaan tour pada papan persegi N x N (Schwenk 1991):
      - closed tour ada  <=> N genap dan N >= 6
      - open tour ada    <=> N = 1 atau N >= 5
    Tambahan untuk N ganjil: jumlah kotak ganjil, dan kuda selalu berpindah
    warna, sehingga tour harus mulai (dan berakhir) di warna mayoritas,
    yaitu kotak dengan (baris + kolom) genap.
    """
    if n == 1:
        return not closed
    if closed:
        return n >= 6 and n % 2 == 0
    if n < 5:
        return False
    if n % 2 == 1 and start is not None and (start[0] + start[1]) % 2 == 1:
        return False
    return True


def why_impossible(n, closed, start=None):
    if closed and n % 2 == 1:
        return (f"Closed tour tidak mungkin pada papan {n}x{n}: jumlah kotak "
                "ganjil, padahal Hamilton cycle pada graph bipartit harus genap.")
    if closed:
        return f"Closed tour hanya ada untuk papan genap dengan N >= 6."
    if n < 5:
        return f"Open tour tidak ada untuk papan {n}x{n} (minimal 5x5)."
    return (f"Pada papan ganjil {n}x{n}, tour harus mulai dari kotak berwarna "
            "mayoritas (warna sama dengan a1). Pilih kotak lain.")


def _warnsdorff(n, start, rng):
    visited = [[False] * n for _ in range(n)]
    path = [start]
    visited[start[0]][start[1]] = True
    cur = start

    def degree(sq):
        return sum(1 for nb in neighbors(*sq, n) if not visited[nb[0]][nb[1]])

    for _ in range(n * n - 1):
        cands = [sq for sq in neighbors(*cur, n) if not visited[sq[0]][sq[1]]]
        if not cands:
            return path  # buntu
        best = min(degree(sq) for sq in cands)
        ties = [sq for sq in cands if degree(sq) == best]
        cur = rng.choice(ties)
        visited[cur[0]][cur[1]] = True
        path.append(cur)
    return path


def _backtrack(n, start, closed, deadline):
    visited = [[False] * n for _ in range(n)]
    path = [start]
    visited[start[0]][start[1]] = True
    stats = {"nodes": 0}

    def degree(sq):
        return sum(1 for nb in neighbors(*sq, n) if not visited[nb[0]][nb[1]])

    def dfs(cur):
        stats["nodes"] += 1
        if len(path) == n * n:
            return (not closed) or is_attacking(cur, start)
        if time.perf_counter() > deadline:
            return False
        cands = [sq for sq in neighbors(*cur, n) if not visited[sq[0]][sq[1]]]
        cands.sort(key=degree)
        for sq in cands:
            visited[sq[0]][sq[1]] = True
            path.append(sq)
            if dfs(sq):
                return True
            path.pop()
            visited[sq[0]][sq[1]] = False
        return False

    ok = dfs(start)
    return (path if ok else None), stats["nodes"]


class TourResult:
    def __init__(self, path, n, closed, method, attempts, elapsed):
        self.path = path
        self.n = n
        self.closed = closed
        self.method = method
        self.attempts = attempts
        self.elapsed = elapsed

    @property
    def found(self):
        return self.path is not None


def solve(n=8, start=(0, 0), closed=False, seed=None, max_attempts=5000,
          time_limit=10.0):
    """
    Cari knight's tour. Mengembalikan TourResult (path = list (baris, kolom)
    sepanjang n*n, atau None jika gagal).
    """
    import sys
    sys.setrecursionlimit(max(10000, n * n * 4))
    t0 = time.perf_counter()
    if not tour_exists(n, closed, start):
        return TourResult(None, n, closed, "tidak mungkin", 0, 0.0)

    rng = random.Random(seed)
    # Untuk closed tour (Hamilton cycle), cycle bisa dimulai dari vertex mana
    # saja. Jadi kita juga boleh mencari cycle dari kotak lain lalu memutar
    # (rotate) urutannya agar dimulai dari kotak pilihan pengguna.
    origins = [start]
    if closed:
        others = [(r, c) for r in range(n) for c in range(n) if (r, c) != start]
        rng.shuffle(others)
        origins += others
    attempt = 0
    while attempt < max_attempts and time.perf_counter() - t0 < time_limit / 2:
        origin = origins[(attempt // 20) % len(origins)] if closed else start
        attempt += 1
        path = _warnsdorff(n, origin, rng)
        if len(path) != n * n:
            continue
        if not closed:
            return TourResult(path, n, closed, "Warnsdorff", attempt,
                              time.perf_counter() - t0)
        if is_attacking(path[-1], path[0]):
            k = path.index(start)
            path = path[k:] + path[:k]
            method = "Warnsdorff" if origin == start else "Warnsdorff + rotasi cycle"
            return TourResult(path, n, closed, method, attempt, time.perf_counter() - t0)

    path, nodes = _backtrack(n, start, closed, t0 + time_limit)
    return TourResult(path, n, closed, "Backtracking + Warnsdorff", nodes,
                      time.perf_counter() - t0)


def validate(path, n, closed):
    """Periksa: semua kotak dikunjungi tepat sekali & setiap langkah sah."""
    if path is None or len(path) != n * n:
        return False, "jumlah kotak tidak lengkap"
    if len(set(path)) != n * n:
        return False, "ada kotak yang dikunjungi lebih dari sekali"
    for a, b in zip(path, path[1:]):
        if not is_attacking(a, b):
            return False, f"langkah {to_notation(*a)} -> {to_notation(*b)} tidak sah"
    if closed and not is_attacking(path[-1], path[0]):
        return False, "kotak terakhir tidak menyerang kotak awal"
    return True, "valid"


def board_text(path, n):
    """Papan bernomor urutan langkah (rank n di atas, seperti papan catur)."""
    order = {sq: i + 1 for i, sq in enumerate(path)}
    w = len(str(n * n)) + 1
    sep = "   +" + ("-" * (w + 1) + "+") * n
    lines = [sep]
    for r in range(n - 1, -1, -1):
        row = "".join(f" {order.get((r, c), 0):>{w}}|" for c in range(n))
        lines.append(f"{r + 1:>2} |{row}")
        lines.append(sep)
    lines.append("    " + "".join(f" {chr(97 + c):>{w}} " for c in range(n)))
    return "\n".join(lines)


if __name__ == "__main__":
    import argparse
    import sys
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Knight's Tour (mode teks)")
    ap.add_argument("--size", type=int, default=8)
    ap.add_argument("--start", default="a1")
    ap.add_argument("--closed", action="store_true")
    ap.add_argument("--seed", type=int)
    a = ap.parse_args()
    st = from_notation(a.start, a.size)
    res = solve(a.size, st, a.closed, a.seed)
    if not res.found:
        sys.exit(f"Tour tidak ditemukan ({res.method}).")
    ok, msg = validate(res.path, a.size, a.closed)
    print(board_text(res.path, a.size))
    print(f"Metode: {res.method} | percobaan/node: {res.attempts} | "
          f"{res.elapsed * 1000:.1f} ms | validasi: {msg}")
    print("Rute:", " -> ".join(to_notation(*sq) for sq in res.path))
