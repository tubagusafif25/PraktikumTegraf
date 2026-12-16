"""
Tugas Praktikum 1 - Largest Monotonically Increasing Subsequence
Cara pakai:
    python main.py                          -> menu interaktif
    python main.py --seq "4 1 13 7 0 2 8 11 3"
    python main.py --file data.txt
    python main.py --random 15 --seed 7
Opsi tambahan: --non-strict, --decreasing, --all, --no-tree
"""

import argparse
import random
import sys

from lis import build_tree, lis_length_fast, all_lis, render_tree

CONTOH_SLIDE = [4, 1, 13, 7, 0, 2, 8, 11, 3]


def parse_numbers(text):
    """Terima pemisah spasi, koma, titik koma, atau baris baru."""
    for sep in ",;\n\t":
        text = text.replace(sep, " ")
    nums = []
    for tok in text.split():
        try:
            v = float(tok)
            nums.append(int(v) if v.is_integer() else v)
        except ValueError:
            raise ValueError(f"'{tok}' bukan bilangan yang valid")
    return nums


def solve(seq, strict=True, decreasing=False, show_all=False, show_tree=True,
          max_show=50):
    jenis = "turun" if decreasing else "naik"
    jenis += " (strict)" if strict else " (non-strict)"
    print("=" * 60)
    print(f"Urutan ({len(seq)} bilangan): {' '.join(map(str, seq))}")
    print(f"Jenis subsequence : monoton {jenis}")
    print("=" * 60)
    if not seq:
        print("Urutan kosong, tidak ada subsequence.")
        return

    res = build_tree(seq, strict, decreasing)
    fast = lis_length_fast(seq, strict, decreasing)
    idx = res.one_lis_indices()

    if show_tree:
        print("\nTree yang terbentuk (* = vertex pada LIS terpilih):")
        print(render_tree(res, highlight=idx))
        n_v = len(seq) + 1
        print(f"\nJumlah vertex (termasuk root) = {n_v}, jumlah edge = {n_v - 1}"
              f"  -> sesuai Teorema 2-2 (e = v - 1)")

    print(f"\nPanjang LIS (dari tree)        : {res.length}")
    print(f"Panjang LIS (verifikasi O(nlogn)): {fast}  "
          f"{'✔ cocok' if fast == res.length else '✘ TIDAK cocok'}")
    print(f"Salah satu LIS : {' -> '.join(map(str, res.one_lis()))}")
    print(f"Posisi (indeks): {idx}")

    if show_all:
        semua = all_lis(seq, strict, decreasing, limit=max_show + 1)
        unik = []
        for p in semua:
            vals = [seq[i] for i in p]
            if vals not in unik:
                unik.append(vals)
        lebih = len(semua) > max_show
        print(f"\nSemua LIS (berbeda nilai) — {len(unik)}"
              f"{'+' if lebih else ''} buah:")
        for k, vals in enumerate(unik[:max_show], 1):
            print(f"  {k:>2}. {' -> '.join(map(str, vals))}")
        if lebih:
            print(f"  ... (dibatasi {max_show} hasil)")
    print()


def ask_yes(prompt, default=False):
    ans = input(prompt + (" [Y/n] " if default else " [y/N] ")).strip().lower()
    return default if not ans else ans.startswith("y")


def interactive():
    strict, decreasing, show_all, show_tree = True, False, True, True
    while True:
        print("\n===== LARGEST MONOTONICALLY INCREASING SUBSEQUENCE =====")
        print("1. Pakai contoh dari slide (4, 1, 13, 7, 0, 2, 8, 11, 3)")
        print("2. Input urutan manual")
        print("3. Baca urutan dari file")
        print("4. Buat urutan acak")
        print(f"5. Pengaturan  [strict={strict}, turun={decreasing}, "
              f"semua LIS={show_all}, tampil tree={show_tree}]")
        print("0. Keluar")
        pilih = input("Pilihan: ").strip()
        try:
            if pilih == "1":
                seq = CONTOH_SLIDE
            elif pilih == "2":
                seq = parse_numbers(input("Masukkan bilangan (pisah spasi/koma): "))
            elif pilih == "3":
                path = input("Path file: ").strip().strip('"')
                with open(path, encoding="utf-8") as f:
                    seq = parse_numbers(f.read())
            elif pilih == "4":
                n = int(input("Jumlah bilangan: "))
                lo = int(input("Nilai minimum: ") or 0)
                hi = int(input("Nilai maksimum: ") or 99)
                seq = [random.randint(lo, hi) for _ in range(n)]
            elif pilih == "5":
                strict = ask_yes("Strict (a < b, tanpa nilai sama)?", strict)
                decreasing = ask_yes("Cari subsequence TURUN?", decreasing)
                show_all = ask_yes("Tampilkan semua LIS?", show_all)
                show_tree = ask_yes("Tampilkan tree?", show_tree)
                continue
            elif pilih == "0":
                return
            else:
                print("Pilihan tidak dikenal.")
                continue
            solve(seq, strict, decreasing, show_all, show_tree)
        except (ValueError, OSError) as e:
            print(f"Error: {e}")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Largest Monotonically Increasing Subsequence")
    src = ap.add_mutually_exclusive_group()
    src.add_argument("--seq", help='urutan bilangan, mis. "4 1 13 7 0 2 8 11 3"')
    src.add_argument("--file", help="file teks berisi urutan bilangan")
    src.add_argument("--random", type=int, metavar="N", help="buat N bilangan acak")
    src.add_argument("--example", action="store_true", help="pakai contoh dari slide")
    ap.add_argument("--min", type=int, default=0, help="nilai minimum acak")
    ap.add_argument("--max", type=int, default=99, help="nilai maksimum acak")
    ap.add_argument("--seed", type=int, help="seed acak (agar hasil bisa diulang)")
    ap.add_argument("--non-strict", action="store_true", help="izinkan nilai sama (<=)")
    ap.add_argument("--decreasing", action="store_true", help="cari subsequence turun")
    ap.add_argument("--all", action="store_true", help="tampilkan semua LIS")
    ap.add_argument("--no-tree", action="store_true", help="jangan tampilkan tree")
    args = ap.parse_args()

    if not (args.seq or args.file or args.random or args.example):
        interactive()
        return

    try:
        if args.seq:
            seq = parse_numbers(args.seq)
        elif args.file:
            with open(args.file, encoding="utf-8") as f:
                seq = parse_numbers(f.read())
        elif args.random:
            rng = random.Random(args.seed)
            seq = [rng.randint(args.min, args.max) for _ in range(args.random)]
        else:
            seq = CONTOH_SLIDE
    except (ValueError, OSError) as e:
        sys.exit(f"Error: {e}")

    solve(seq, strict=not args.non_strict, decreasing=args.decreasing,
          show_all=args.all, show_tree=not args.no_tree)


if __name__ == "__main__":
    main()
