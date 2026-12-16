# Tugas Praktikum 2 – The Knight's Tour

## Soal

Bidak kuda diletakkan di kotak mana saja, lalu harus mengunjungi semua kotak papan catur 8×8 dengan gerakan kuda. Ada dua mode:

- **Open tour**: perjalanan boleh berakhir di kotak mana saja.
- **Closed tour**: perjalanan berakhir di *attacking square*, yaitu kotak yang bisa menyerang kotak awal.

Program harus menampilkan rute perjalanannya.

## Pemodelan graph

| Konsep | Pada papan catur |
|--------|------------------|
| Vertex | setiap kotak (N² vertex) |
| Edge   | dua kotak yang bisa dicapai satu lompatan kuda |
| Open tour | **Hamilton path** |
| Closed tour | **Hamilton cycle** (graph bersifat Hamiltonian) |

Graph kuda bersifat **bipartit**, karena setiap lompatan selalu berpindah warna kotak. Akibatnya:

- Closed tour hanya mungkin untuk N genap dan N ≥ 6, karena Hamilton cycle pada graph bipartit butuh jumlah vertex genap.
- Pada papan ganjil (5×5, 7×7), open tour harus dimulai dari kotak berwarna mayoritas.

Program mengecek syarat-syarat ini dan menjelaskannya ke pengguna kalau tour tidak mungkin dibuat.

## Algoritma

1. **Warnsdorff's heuristic.** Dari posisi sekarang, kuda selalu pindah ke kotak tetangga yang **derajatnya paling kecil**, yaitu yang punya paling sedikit langkah lanjutan ke kotak yang belum dikunjungi. Kotak yang sulit dijangkau jadi dihabiskan lebih dulu. Kalau ada seri, dipilih acak, sehingga setiap percobaan bisa menghasilkan rute berbeda.
2. **Closed tour.** Warnsdorff diulang sampai kotak terakhir menyerang kotak awal. Karena Hamilton cycle bisa dimulai dari vertex mana saja, cycle yang ditemukan dari kotak lain boleh **dirotasi** supaya dimulai dari kotak pilihan pengguna.
3. **Backtracking (DFS).** Kalau heuristik gagal, program memakai DFS dengan urutan Warnsdorff dan batas waktu, sehingga pencarian tetap lengkap.
4. **Validasi.** Setiap hasil dicek: semua N² kotak dikunjungi tepat sekali, setiap langkah berbentuk L, dan untuk closed tour kotak terakhir menyerang kotak awal.

Hasil pengujian: semua kotak awal pada papan 5×5 sampai 12×12, untuk open dan closed tour, menghasilkan tour yang valid dalam waktu kurang dari 1 detik.

## Fitur GUI (`gui.py`)

- **Klik kotak** untuk memilih posisi awal kuda, atau pakai tombol *Kotak awal acak*.
- Ukuran papan bisa diatur dari **5×5 sampai 12×12**.
- Pilihan mode **Open tour** atau **Closed tour**. Pada closed tour, garis penutup ke kotak awal digambar **merah**.
- **Animasi** kuda berjalan, dengan kontrol Play/Pause, Maju/Mundur per langkah, Tampil semua, dan pengatur kecepatan (1–60 langkah/detik).
- Nomor urut langkah dan garis rute bisa dinyalakan atau dimatikan.
- **Petunjuk derajat Warnsdorff**: kotak tujuan berikutnya diberi bingkai hijau beserta angka derajatnya. Fitur ini memperlihatkan cara heuristik memilih langkah.
- **Mode manual**: pengguna menjalankan kuda sendiri dengan klik, lengkap dengan undo dan peringatan kalau buntu atau langkahnya tidak sah.
- Panel info menampilkan metode, jumlah percobaan, waktu, hasil validasi, posisi sekarang, dan rute terakhir.
- **Simpan gambar** papan ke PNG dan **ekspor rute** ke `.txt`. Keduanya disimpan di folder `output/`.

### Shortcut keyboard

| Tombol | Fungsi |
|--------|--------|
| `Enter` | Cari tour |
| `Space` | Play / Pause |
| `→` / `←` | Maju / mundur satu langkah (di mode manual, `←` = undo) |
| `+` / `-` | Percepat / perlambat |
| `O` / `C` | Open / Closed tour |
| `N` / `L` / `H` | Nomor / garis / petunjuk derajat |
| `M` | Mode manual |
| `S` | Simpan gambar |
| `R` | Reset |
| `Esc` | Keluar |

## Cara menjalankan

```bash
pip install pygame
python gui.py
```

Solver juga bisa dijalankan dalam mode teks:

```bash
python knight_tour.py --size 8 --start a1 --closed
```
