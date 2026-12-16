"""
Inti algoritma Largest Monotonically Increasing Subsequence (LIS)
dengan pendekatan TREE (Teori Graf - Pertemuan Tree, hal. 3).

Ide pendekatan tree:
  - Buat sebuah root virtual (level 0).
  - Setiap bilangan a[i] diproses berurutan dan dijadikan vertex baru.
    Vertex a[i] dipasang sebagai child dari vertex a[j] (j < i, a[j] < a[i])
    yang memiliki level paling dalam. Jika tidak ada, a[i] menjadi child root.
  - Karena setiap vertex hanya punya satu parent dan tidak ada cycle,
    struktur yang terbentuk adalah sebuah TREE (connected acyclic graph)
    dengan v vertex dan v - 1 edge (Teorema 2-2).
  - Setiap path dari root ke sebuah vertex adalah subsequence yang naik.
    Level vertex = panjang subsequence naik terpanjang yang berakhir di situ.
  - Path dari root ke vertex dengan level terdalam = LIS.
    (Teorema 2-1: path dari root ke vertex itu unik.)
"""

from bisect import bisect_left, bisect_right

ROOT = -1  # indeks root virtual


class LISResult:
    def __init__(self, seq, level, parent, children, length, best_end,
                 strict, decreasing):
        self.seq = seq            # urutan bilangan asli
        self.level = level        # level[i] = level vertex a[i] di tree
        self.parent = parent      # parent[i] = indeks parent (ROOT = -1)
        self.children = children  # children[p] = list indeks child
        self.length = length      # panjang LIS
        self.best_end = best_end  # indeks vertex terdalam (ujung LIS)
        self.strict = strict
        self.decreasing = decreasing

    def path_to(self, i):
        """Path unik dari root ke vertex i (berupa list indeks)."""
        path = []
        while i != ROOT:
            path.append(i)
            i = self.parent[i]
        return path[::-1]

    def one_lis(self):
        return [self.seq[i] for i in self.path_to(self.best_end)]

    def one_lis_indices(self):
        return self.path_to(self.best_end)


def _ok(a, b, strict, decreasing):
    """Apakah b boleh berada setelah a dalam subsequence?"""
    if decreasing:
        return a > b if strict else a >= b
    return a < b if strict else a <= b


def build_tree(seq, strict=True, decreasing=False):
    """Bangun tree LIS. Kompleksitas O(n^2)."""
    n = len(seq)
    level = [0] * n
    parent = [ROOT] * n
    children = {ROOT: []}
    for i in range(n):
        children[i] = []
        best_parent, best_level = ROOT, 0
        for j in range(i):
            if _ok(seq[j], seq[i], strict, decreasing) and level[j] > best_level:
                best_parent, best_level = j, level[j]
        parent[i] = best_parent
        level[i] = best_level + 1
        children[best_parent].append(i)

    if n == 0:
        return LISResult(seq, level, parent, children, 0, ROOT, strict, decreasing)
    best_end = max(range(n), key=lambda k: (level[k], -k))
    return LISResult(seq, level, parent, children, level[best_end], best_end,
                     strict, decreasing)


def lis_length_fast(seq, strict=True, decreasing=False):
    """Verifikasi panjang LIS dengan algoritma patience sorting O(n log n)."""
    tails = []
    for x in seq:
        v = -x if decreasing else x
        pos = bisect_left(tails, v) if strict else bisect_right(tails, v)
        if pos == len(tails):
            tails.append(v)
        else:
            tails[pos] = v
    return len(tails)


def all_lis(seq, strict=True, decreasing=False, limit=1000):
    """
    Enumerasi SEMUA LIS (berdasarkan posisi indeks) memakai DAG
    'j -> i jika j < i dan a[j] < a[i]'. Dibatasi `limit` hasil.
    Mengembalikan list of list indeks.
    """
    n = len(seq)
    if n == 0:
        return []
    L = [1] * n
    for i in range(n):
        for j in range(i):
            if _ok(seq[j], seq[i], strict, decreasing) and L[j] + 1 > L[i]:
                L[i] = L[j] + 1
    best = max(L)
    results = []

    def back(i, acc):
        if len(results) >= limit:
            return
        acc.append(i)
        if L[i] == 1:
            results.append(acc[::-1])
        else:
            for j in range(i):
                if L[j] == L[i] - 1 and _ok(seq[j], seq[i], strict, decreasing):
                    back(j, acc)
        acc.pop()

    for i in range(n):
        if L[i] == best:
            back(i, [])
    results.sort()
    return results


def render_tree(res, highlight=None):
    """Gambar tree dalam bentuk teks (ASCII)."""
    highlight = set(highlight or [])
    lines = ["(root)  level 0"]

    def label(i):
        mark = " *" if i in highlight else ""
        return f"{res.seq[i]} [idx {i}, level {res.level[i]}]{mark}"

    def walk(node, prefix):
        kids = res.children[node]
        for k, c in enumerate(kids):
            last = k == len(kids) - 1
            lines.append(prefix + ("└── " if last else "├── ") + label(c))
            walk(c, prefix + ("    " if last else "│   "))

    walk(ROOT, "")
    return "\n".join(lines)
